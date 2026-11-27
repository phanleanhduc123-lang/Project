# Transaction Risk Monitoring | SQL & Python

A reproducible portfolio project for transaction monitoring. Python simulates 12,000 transactions across 500 customers, SQLite scores each transaction, and Python exports an investigation queue and evaluates alert performance against simulation labels.

## Run locally

Python 3.10+ with SQLite 3.25+ is required. The project uses the Python standard library.

```bash
python run.py
python run.py --review-threshold 3 --out output/threshold-3
python run.py --review-threshold 5 --out output/threshold-5
```

## Detection logic

The SQL query uses `LAG` partitioned by customer to compare a transaction with the customer's immediately preceding transaction. Equal timestamps are ordered by transaction ID. The first transaction has no change or velocity signals, but can still receive amount points.

| Signal | Points |
|---|---:|
| Device changed | 2 |
| IP address changed | 1 |
| City changed | 2 |
| Channel changed | 1 |
| Previous transaction was at most 5 minutes earlier | 2 |
| Amount was at least VND 10 million | 2 |

Scores of 4–6 are **Review**, and scores of 7–10 are **High** by default. These thresholds are illustrative. Simulation labels are held separately and used only for evaluation.

## Sample run

Seed 42 produced 383 alerts (3.19% of transactions), including 104 High and 279 Review. There were 132 detected and 112 missed simulated abuse events, as well as 251 alerts on legitimate transactions.

| Review threshold | Alerts | True positives | False positives | Precision | Recall |
|---:|---:|---:|---:|---:|---:|
| 3 | 832 | 149 | 683 | 17.91% | 61.07% |
| 4 | 383 | 132 | 251 | 34.46% | 54.10% |
| 5 | 219 | 113 | 106 | 51.60% | 46.31% |

At threshold 4, the rules detected 99 of 99 simulated account-takeover events and 33 of 74 rapid-abuse events. All 71 low-signal events were missed. The previous-transaction comparison can flag the return to a normal device or location after an unusual transaction. The results describe the generated scenarios only. Customer-specific baselines and validation on an independent labeled dataset would be needed to assess real-world usefulness.

## Outputs

| File | Contents |
|---|---|
| `output/scored_transactions.csv` | All records with UTC timestamps, signal flags, scores and severity |
| `output/alerts.csv` | Alert queue ordered by descending risk score, then timestamp |
| `output/simulation_labels.csv` | Scenario per transaction ID for evaluation |
| `output/summary.json` | Alert volumes, confusion matrix, precision, recall and counts by scenario |

The simulation uses artificial device identifiers and documentation-range IP addresses. City is generated directly as a transaction attribute.
