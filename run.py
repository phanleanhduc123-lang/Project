"""Generate synthetic transactions, score them in SQLite and export review files."""
import argparse
import csv
import json
import random
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent
BASE_TS = 1767225600  # 2026-01-01 00:00 UTC
CITIES = ("Ha Noi", "Hai Phong", "Thanh Hoa", "Da Nang", "Ho Chi Minh City")
CHANNELS = ("Mobile", "Web", "ATM")
RULES = ("device_changed", "ip_changed", "city_changed", "channel_changed",
         "rapid_repeat", "high_amount")


def simulate(seed):
    rng = random.Random(seed)
    transactions = []
    labels = {}
    for customer in range(1, 501):
        home = rng.choice(CITIES)
        device = f"D{customer:04d}-A"
        ip = f"192.0.2.{1 + (customer - 1) % 254}"
        timestamp = BASE_TS + rng.randrange(86400)
        for index in range(24):
            transaction_id = len(transactions) + 1
            scenario = "routine"
            timestamp += rng.randint(1800, 172800)
            row = [transaction_id, customer, timestamp,
                   10_000 * int(rng.lognormvariate(4.4, 0.85) + 1),
                   device, ip, home, rng.choices(CHANNELS, (85, 10, 5))[0]]
            if index > 0:
                roll = rng.random()
                if roll < 0.008:
                    scenario = "account_takeover"
                    row[3:] = [rng.randrange(12, 35) * 1_000_000,
                               f"D{customer:04d}-X", "203.0.113.55",
                               rng.choice([city for city in CITIES if city != home]), "Web"]
                elif roll < 0.015:
                    scenario = "rapid_abuse"
                    timestamp = transactions[-1][2] + rng.randint(1, 300)
                    row[2:4] = [timestamp, rng.randrange(3, 16) * 1_000_000]
                elif roll < 0.022:
                    scenario = "low_signal_abuse"
                    row[3] = rng.randrange(4, 10) * 1_000_000
                elif roll < 0.05:
                    # Legitimate changes can also trigger alerts.
                    scenario = "legitimate_travel"
                    row[5:7] = ["198.51.100.20",
                                rng.choice([city for city in CITIES if city != home])]
                elif roll < 0.07:
                    scenario = "legitimate_large_payment"
                    row[3] = rng.randrange(10, 28) * 1_000_000
            transactions.append(tuple(row))
            labels[transaction_id] = scenario
    return transactions, labels


def score(transactions, review_threshold, high_threshold):
    sql = (ROOT / "sql" / "monitor.sql").read_text(encoding="utf-8")
    with closing(sqlite3.connect(":memory:")) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("""
            CREATE TABLE transactions (
                transaction_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL,
                ts INTEGER NOT NULL, amount_vnd INTEGER NOT NULL,
                device TEXT NOT NULL, ip TEXT NOT NULL, city TEXT NOT NULL,
                channel TEXT NOT NULL
            )
        """)
        connection.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                               transactions)
        return [dict(row) for row in connection.execute(sql, {
            "velocity_seconds": 300, "high_amount_vnd": 10_000_000,
            "review_threshold": review_threshold, "high_threshold": high_threshold,
        })]


def evaluate(scored, labels):
    outcomes = Counter()
    scenarios = {}
    for row in scored:
        scenario = labels[row["transaction_id"]]
        injected = scenario in {"account_takeover", "rapid_abuse", "low_signal_abuse"}
        alerted = row["severity"] != "None"
        outcomes[injected, alerted] += 1
        counts = scenarios.setdefault(scenario, {"transactions": 0, "alerts": 0})
        counts["transactions"] += 1
        counts["alerts"] += alerted
    tp, fp = outcomes[True, True], outcomes[False, True]
    fn, tn = outcomes[True, False], outcomes[False, False]
    return {
        "transactions": len(scored),
        "alerts": tp + fp,
        "alert_rate": round((tp + fp) / len(scored), 4),
        "severity_counts": dict(Counter(row["severity"] for row in scored)),
        "true_positive": tp, "false_positive": fp, "false_negative": fn, "true_negative": tn,
        "precision": round(tp / (tp + fp), 4) if tp + fp else None,
        "recall": round(tp / (tp + fn), 4) if tp + fn else None,
        "signals_among_alerts": {
            rule: sum(row[rule] for row in scored if row["severity"] != "None")
            for rule in RULES
        },
        "scenarios": scenarios,
    }


def write_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--review-threshold", type=int, default=4)
    parser.add_argument("--high-threshold", type=int, default=7)
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    if not 1 <= args.review_threshold < args.high_threshold <= 10:
        parser.error("Require 1 <= review threshold < high threshold <= 10.")

    transactions, labels = simulate(args.seed)
    scored = score(transactions, args.review_threshold, args.high_threshold)
    summary = evaluate(scored, labels)
    summary.update(seed=args.seed, review_threshold=args.review_threshold,
                   high_threshold=args.high_threshold, velocity_seconds=300,
                   high_amount_vnd=10_000_000)
    args.out.mkdir(parents=True, exist_ok=True)
    for row in scored:
        row["ts"] = datetime.fromtimestamp(row["ts"], timezone.utc).isoformat()
        row["reasons"] = "|".join(rule for rule in RULES if row[rule])
    alerts = sorted((row for row in scored if row["severity"] != "None"),
                    key=lambda row: (-row["risk_score"], row["ts"], row["transaction_id"]))
    write_csv(args.out / "scored_transactions.csv", list(scored[0]), scored)
    write_csv(args.out / "alerts.csv", list(scored[0]), alerts)
    write_csv(args.out / "simulation_labels.csv", ["transaction_id", "scenario"],
              ({"transaction_id": key, "scenario": value} for key, value in labels.items()))
    result = json.dumps(summary, indent=2) + "\n"
    (args.out / "summary.json").write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
