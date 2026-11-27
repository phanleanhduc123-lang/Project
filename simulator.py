"""Generate a fixed population with benign changes and labeled abuse episodes."""
import random

BASE_TS = 1767225600
DAY = 86400
WARMUP_END = 30
CALIBRATION_END = 60
END = 90
TRANSACTION_COUNT = 10_000
CITIES = ("Ha Noi", "Hai Phong", "Thanh Hoa", "Da Nang", "Ho Chi Minh City")


def simulate(seed):
    rng = random.Random(seed)
    episodes = []
    labels = {}

    for customer in range(1, 501):
        home = rng.choice(CITIES)
        alternate_city = rng.choice([city for city in CITIES if city != home])
        usual_amount = rng.randrange(250_000, 2_000_001, 50_000)
        device = f"C{customer:04d}-A"
        ip_suffix = 1 + (customer - 1) % 254
        for day in range(END):
            if rng.random() < 0.38:
                continue
            timestamp = BASE_TS + DAY * day + rng.randrange(8 * 3600, 21 * 3600)
            amount = int(usual_amount * rng.lognormvariate(0, 0.6))
            city = home
            ip = f"192.0.2.{ip_suffix}"
            channel = rng.choices(("Mobile", "Web", "E-commerce", "POS", "iPOS", "ATM"), (35, 12, 19, 15, 11, 8))[0]
            roll = rng.random()
            scenario = "routine"
            rows = [(timestamp, amount, device, ip, city, channel)]
            if roll < 0.009:
                scenario = "account_takeover"
                rows = [(timestamp, amount * 8, f"C{customer:04d}-X",
                         "203.0.113.55", alternate_city, "Web")]
            elif roll < 0.017:
                scenario = "rapid_abuse"
                rows = [(timestamp + step * 80, 1_400_000, device, ip, city, channel)
                        for step in range(4)]
            elif roll < 0.026:
                scenario = "shared_device_abuse"
                rows = [(timestamp, amount * 2, f"POOL-{day % 3}",
                         "203.0.113.100", city, "Mobile")]
            elif roll < 0.032:
                scenario = "low_signal_abuse"
                rows = [(timestamp, amount * 2, device, ip, city, channel)]
            elif roll < 0.042:
                scenario = "card_testing_cashout"
                rows = [(timestamp, 25_000, device, ip, city, "E-commerce"),
                        (timestamp + 240, 40_000, device, ip, city, "iPOS"),
                        (timestamp + 540, 4_000_000, device, ip, city, "ATM")]
            elif roll < 0.048:
                # A routine purchase followed by cash withdrawal is a plausible lookalike.
                rows = [(timestamp, amount, device, ip, city, "POS"),
                        (timestamp + 480, 500_000, device, ip, city, "ATM")]
            elif roll < 0.065:
                rows = [(timestamp, amount, device, f"198.51.100.{ip_suffix}",
                         alternate_city, channel)]
            elif roll < 0.084:
                device = f"C{customer:04d}-{day}"
                rows = [(timestamp, amount, device, ip, city, channel)]
            elif roll < 0.115:
                rows = [(timestamp, amount * 7, device, ip, city, channel)]
            elif roll < 0.13:
                rows = [(timestamp + step * 90, amount, device, ip, city, channel)
                        for step in range(3)]

            enriched = []
            for ts, value, dev, address, location, ch in rows:
                digital = ch in ("Mobile", "Web")
                physical = ch in ("POS", "iPOS", "ATM")
                recipient = ""
                if digital:
                    recipient = f"B{customer}-{rng.randrange(1, 5)}"
                    if scenario == "shared_device_abuse":
                        recipient = f"BEN-{day % 3}"
                merchant = f"M{rng.randrange(1, 101):03}" if ch in ("E-commerce", "POS", "iPOS") else ""
                terminal = f"{ch}-{location}-{merchant or rng.randrange(1, 20)}" if physical else ""
                instrument = "Account" if digital else "Card"
                if ch == "iPOS" and scenario != "card_testing_cashout":
                    instrument = rng.choice(("QR", "Card"))
                operation = "Transfer" if digital else ("Withdrawal" if ch == "ATM" else "Purchase")
                enriched.append((ts, value, "" if physical else dev, "" if physical else address,
                                 location, ch, instrument, operation, recipient, merchant, terminal))
            episodes.append((day, customer, scenario, enriched))

    # Sample whole customer-days so a burst always keeps all of its transactions.
    rng.shuffle(episodes)
    events = []
    for day, customer, scenario, rows in episodes:
        if len(rows) > TRANSACTION_COUNT - len(events):
            continue
        if scenario != "routine":
            labels[day, customer] = scenario
        events.extend((customer, *row) for row in rows)
        if len(events) == TRANSACTION_COUNT:
            break
    if len(events) != TRANSACTION_COUNT:
        raise RuntimeError("Could not generate a complete dataset")
    events.sort(key=lambda row: (row[1], row[0]))
    events = [(key, *row) for key, row in enumerate(events, start=1)]
    return events, labels
