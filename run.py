"""Backtest transaction risk rules and export a ranked case queue."""
import argparse
import csv
import json
import sqlite3
from collections import Counter
from contextlib import closing
from datetime import datetime, timezone
from pathlib import Path

from validation import analyze_rules
from investigations import export_investigations
from dashboard import render_dashboard
from simulator import BASE_TS, CALIBRATION_END, DAY, END, TRANSACTION_COUNT, WARMUP_END, simulate

ROOT = Path(__file__).resolve().parent
TRANSACTION_COLUMNS = ("transaction_id", "customer_id", "ts", "amount_vnd",
                       "device", "ip", "city", "channel", "instrument", "operation",
                       "beneficiary", "merchant", "terminal")
WEIGHTS = {"new_device": 2, "new_ip": 1, "new_city": 2, "new_channel": 1,
           "amount_outlier": 3, "burst": 4, "shared_device": 4,
           "cross_channel_cashout": 6, "linked_beneficiary": 4}
RULES = tuple(WEIGHTS)


def read_sql(name):
    return (ROOT / "sql" / name).read_text(encoding="utf-8")


def build_scores(connection, transactions):
    connection.row_factory = sqlite3.Row
    connection.executescript("""
        CREATE TABLE transactions (
            transaction_id INTEGER PRIMARY KEY, customer_id INTEGER NOT NULL,
            ts INTEGER NOT NULL, amount_vnd INTEGER NOT NULL, device TEXT NOT NULL,
            ip TEXT NOT NULL, city TEXT NOT NULL, channel TEXT NOT NULL, instrument TEXT, operation TEXT, beneficiary TEXT, merchant TEXT, terminal TEXT
        );
        CREATE INDEX customer_time ON transactions(customer_id, ts, transaction_id);
        CREATE INDEX beneficiary_time ON transactions(beneficiary, ts);
        CREATE INDEX device_time ON transactions(device, ts, transaction_id);
    """)
    connection.executemany("INSERT INTO transactions VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                           (tuple(row) + ("",) * (13 - len(row)) for row in transactions))
    connection.executescript(read_sql("history.sql"))
    connection.execute("CREATE TEMP TABLE scored AS " + read_sql("monitor.sql"))
    connection.execute("CREATE INDEX scored_time ON scored(ts)")


def queue(connection, start, end, threshold, capacity, baseline=False):
    return [dict(row) for row in connection.execute(read_sql("queue.sql"), {
        "base_ts": BASE_TS, "start_ts": BASE_TS + start * DAY,
        "end_ts": BASE_TS + end * DAY, "threshold": threshold, "capacity": capacity,
        "baseline": baseline,
    })]


def evaluate(cases, labels, start, end):
    actual = {key: scenario for key, scenario in labels.items() if start <= key[0] < end}
    assigned = {(row["day"], row["customer_id"]) for row in cases if row["assigned"]}
    detected = assigned & actual.keys()
    by_scenario = Counter(actual.values())
    hits = Counter(actual[key] for key in detected)
    return {
        "candidates": len(cases),
        "assigned": len(assigned),
        "capacity_overflow": len(cases) - len(assigned),
        "true_positives": len(detected),
        "false_positives": len(assigned - actual.keys()),
        "missed": len(actual) - len(detected),
        "precision": round(len(detected) / len(assigned), 4) if assigned else None,
        "recall": round(len(detected) / len(actual), 4) if actual else None,
        "scenarios": {key: {"total": by_scenario[key], "detected": hits[key]}
                      for key in sorted(by_scenario)},
    }


def calibrate(connection, labels, capacity, baseline=False):
    max_score = 10 if baseline else 27
    runs = []
    for threshold in range(1, max_score + 1):
        cases = queue(connection, WARMUP_END, CALIBRATION_END, threshold, capacity, baseline)
        runs.append({"threshold": threshold,
                     **evaluate(cases, labels, WARMUP_END, CALIBRATION_END)})
    # Maximize detected cases, breaking ties with fewer reviews and a higher floor.
    best = max(runs, key=lambda row: (
        row["true_positives"], -row["assigned"], row["threshold"]))
    return best["threshold"], runs


def write_csv(path, columns, rows):
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=columns)
        writer.writeheader()
        writer.writerows(rows)


def read_transactions(path):
    with path.open(newline="", encoding="utf-8") as file:
        reader = csv.reader(file)
        if tuple(next(reader, ())) != TRANSACTION_COLUMNS:
            raise ValueError("Unexpected transaction CSV header")
        return [(*map(int, row[:4]), *row[4:]) for row in reader]


def export_cases(connection, cases, output):
    columns = ["day", "customer_id", "transaction_id", "ts", "amount_vnd", "risk_score",
               "scored_events", "queue_rank", "assigned", *RULES, "reasons"]
    evidence_ids = [case["transaction_id"] for case in cases if case["assigned"]]
    for case in cases:
        case["ts"] = datetime.fromtimestamp(case["ts"], timezone.utc).isoformat()
        case["reasons"] = "|".join(rule for rule in RULES if case[rule])
    write_csv(output / "cases.csv", columns, cases)

    # Full feature context for the representative transaction of each assigned case.
    connection.execute("CREATE TEMP TABLE evidence_ids (id INTEGER PRIMARY KEY)")
    connection.executemany("INSERT INTO evidence_ids VALUES (?)", [(key,) for key in evidence_ids])
    evidence = connection.execute("""
        SELECT s.* FROM scored s JOIN evidence_ids e ON e.id = s.transaction_id
        ORDER BY s.ts, s.transaction_id
    """)
    write_csv(output / "evidence.csv", [column[0] for column in evidence.description],
              (dict(row) for row in evidence))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--capacity", type=int, default=12, help="Cases per UTC day")
    parser.add_argument("--out", type=Path, default=ROOT / "output")
    args = parser.parse_args()
    if args.capacity < 1:
        parser.error("--capacity must be positive")

    generated, labels = simulate(args.seed)
    args.out.mkdir(parents=True, exist_ok=True)
    source = args.out / "transactions.csv"
    write_csv(source, TRANSACTION_COLUMNS,
              (dict(zip(TRANSACTION_COLUMNS, row)) for row in generated))
    transactions = read_transactions(source)
    if len(transactions) != TRANSACTION_COUNT:
        raise ValueError(f"Expected {TRANSACTION_COUNT} transactions")
    write_csv(args.out / "simulation_labels.csv", ["day", "customer_id", "scenario"],
              ({"day": day, "customer_id": customer, "scenario": scenario}
               for (day, customer), scenario in sorted(labels.items())))
    with closing(sqlite3.connect(":memory:")) as connection:
        build_scores(connection, transactions)
        scored = connection.execute("""
            SELECT transaction_id, customer_id, ts, amount_vnd, risk_score,
                   new_device, new_ip, new_city, new_channel, amount_outlier,
                   burst, shared_device, cross_channel_cashout, linked_beneficiary, channel, baseline_score
            FROM scored ORDER BY transaction_id
        """)
        write_csv(args.out / "scored_transactions.csv",
                  [column[0] for column in scored.description], (dict(row) for row in scored))
        threshold, calibration = calibrate(connection, labels, args.capacity)
        baseline_threshold, baseline_calibration = calibrate(
            connection, labels, args.capacity, baseline=True)
        baseline_cases = queue(connection, CALIBRATION_END, END, baseline_threshold,
                               args.capacity, baseline=True)
        cases = queue(connection, CALIBRATION_END, END, threshold, args.capacity)
        summary = {
            "seed": args.seed, "transactions": len(transactions),
            "daily_capacity": args.capacity, "selected_threshold": threshold,
            "calibration": calibration,
            "baseline_threshold": baseline_threshold,
            "baseline_calibration": baseline_calibration,
            "baseline_holdout": evaluate(baseline_cases, labels, CALIBRATION_END, END),
            "holdout": evaluate(cases, labels, CALIBRATION_END, END),
            "holdout_without_capacity_limit": evaluate(
                queue(connection, CALIBRATION_END, END, threshold, len(transactions)),
                labels, CALIBRATION_END, END),
        }
        summary["sensitivity"] = analyze_rules(connection, labels, threshold, args.capacity,
                                                WEIGHTS, queue, write_csv, args.out)
        export_investigations(connection, labels, args.out, args.seed, RULES, write_csv)
        export_cases(connection, cases, args.out)
    (args.out / "dashboard.html").write_text(render_dashboard(cases, summary), encoding="utf-8")
    result = json.dumps(summary, indent=2) + "\n"
    (args.out / "summary.json").write_text(result, encoding="utf-8")
    print(result, end="")


if __name__ == "__main__":
    main()
