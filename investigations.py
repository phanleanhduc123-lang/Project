"""Build end-of-day investigation files from the scored transaction ledger."""
import json
from collections import defaultdict
from pathlib import Path

from simulator import BASE_TS, DAY


def export_investigations(connection, labels, output, seed, rules, write_csv):
    cases = {}
    histories = defaultdict(list)
    for record in connection.execute("SELECT * FROM scored ORDER BY ts, transaction_id"):
        row = dict(record)
        customer = row["customer_id"]
        day = (row["ts"] - BASE_TS) // DAY
        histories[customer].append(row)
        key = day, customer
        if row["risk_score"] >= 5 and (key not in cases or row["risk_score"] > cases[key]["risk_score"]):
            cases[key] = row
    reports = []
    for (day, customer), row in sorted(cases.items(), key=lambda item: -item[1]["risk_score"]):
        end = BASE_TS + (day + 1) * DAY
        timeline = [dict(id=r["transaction_id"], ts=r["ts"], channel=r["channel"],
                         amount=r["amount_vnd"], instrument=r["instrument"], operation=r["operation"],
                         score=r["risk_score"], flags=[rule for rule in rules if r[rule]],
                         terminal=r["terminal"], device=r["device"], ip=r["ip"],
                         party=r["beneficiary"] or r["merchant"] or r["terminal"], city=r["city"])
                    for r in histories[customer] if row["ts"] - 30 * DAY <= r["ts"] < end]
        peers = connection.execute("""
            SELECT transaction_id, customer_id, ts, channel, device, beneficiary FROM transactions
            WHERE customer_id <> ? AND ts >= ? AND (ts,transaction_id) < (?,?)
              AND ((device <> '' AND device = ?) OR (beneficiary <> '' AND beneficiary = ?))
            ORDER BY ts DESC, transaction_id DESC
        """, (customer, row["ts"] - DAY, row["ts"], row["transaction_id"], row["device"], row["beneficiary"]))
        reports.append(dict(id=row["transaction_id"], customer=customer, day=day,
                            score=row["risk_score"], channel=row["channel"], amount=row["amount_vnd"],
                            device=row["device"], beneficiary=row["beneficiary"],
                            payee_seen=any(r["beneficiary"] == row["beneficiary"]
                                           and row["ts"] - 30 * DAY <= r["ts"]
                                           and (r["ts"], r["transaction_id"]) < (row["ts"], row["transaction_id"])
                                           for r in histories[customer]) if row["beneficiary"] else None,
                            reasons=[rule for rule in rules if row[rule]],
                            prior=row["count_30d"], avg=round(row["avg_amount_30d"] or 0),
                            timeline=timeline, peers=[dict(peer) for peer in peers],
                            label=labels.get((day,customer),"routine")))
    template = Path(__file__).with_name("review.html").read_text(encoding="utf-8")
    payload = json.dumps(reports, separators=(",", ":")).replace("<", "\\u003c")
    (output / "investigations.html").write_text(template.replace("DATA_HERE", payload)
                                                 .replace("SEED_HERE", str(seed)), encoding="utf-8")
    columns = ["id","customer","day","channel","amount","score","reasons","prior","avg"]
    write_csv(output / "investigations.csv", columns,
              ({**{k:r[k] for k in columns}, "reasons":"|".join(r["reasons"])} for r in reports))
