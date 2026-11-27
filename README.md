# Transaction Risk Monitoring | SQL & Python

This portfolio project simulates a bank's daily transaction-monitoring workflow. It generates a fixed dataset of **10,000 synthetic transactions**, reloads that CSV into SQLite and scores every transaction, groups unusual activity into daily cases, ranks them against a review-capacity limit, and backtests the results against a previous-transaction baseline.

## Results

Seed 42, 30-day holdout, 12 cases per day. Both methods use the same transactions, labels and queue rules, with thresholds selected separately on the calibration period.

| Holdout result | Previous-transaction baseline | Behavioral rules |
|---|---:|---:|
| Candidate cases | 601 | 536 |
| Assigned within capacity | 360 | 356 |
| Simulated risk cases detected | 68 | 79 |
| Precision | 18.89% | 22.19% |
| Recall | 64.15% | 74.53% |

The behavioral rules detected **29 of 29 rapid-abuse cases** and **27 of 33 shared-device cases**. The baseline performed better on account takeover, detecting **29 of 29** versus **22 of 29**. With a six-case daily cap and a separately calibrated threshold, the behavioral rules assigned 174 cases and detected 73 (41.95% precision, 68.87% recall).

## Run the project

Use Python 3.10+ with SQLite 3.30+. No third-party libraries are required.

```bash
python run.py
python run.py --capacity 6 --out output/capacity-6
python -m unittest -v
```

The default seed reproduces the [10,000-transaction dataset](examples/dataset.zip). The scored CSV contains the same 10,000 transaction IDs and includes history, calibration, and holdout periods. The investigation queue and reported metrics cover the holdout only.

Open **output/dashboard.html** in a browser. Filter by UTC date, customer ID, or queue status. A [one-day dashboard preview](examples/dashboard.html) can be downloaded from GitHub and opened locally. The [sample case queue](examples/case_queue_sample.csv) can be viewed directly in GitHub.

## Rules and evidence

| Signal | Condition | Points |
|---|---|---:|
| New device | Absent from the customer's prior 30 days | 2 |
| New IP | Absent from the customer's prior 30 days | 1 |
| New city | Absent from the customer's prior 30 days | 2 |
| New channel | Absent from the customer's prior 30 days | 1 |
| Amount outlier | At least 4× the prior 30-day average and VND 3 million | 3 |
| Burst | At least two preceding events within 10 minutes and VND 3.5 million including the current event | 4 |
| Shared device | A different customer used the same device during the prior 24 hours | 4 |

Novelty and amount rules require five historical observations. All lookbacks use only events earlier in the ordered pair `(timestamp, transaction_id)`. The baseline uses `LAG` to compare with the preceding transaction and adds points for a five-minute repeat or a VND 10 million payment.

The queue keeps one case per customer per UTC day with `ROW_NUMBER()`. Its representative transaction has the highest score among that day's candidates, with earliest transaction first on ties. A second `ROW_NUMBER()` ranks those cases across customers and records overflow beyond the review capacity. This is an end-of-day batch queue.

## How the backtest works

- Days 1–30 provide history, days 31–60 select the score threshold, and days 61–90 measure holdout performance.
- Calibration chooses the threshold that detects the most simulated cases within capacity, breaking ties with fewer reviews and then a higher threshold.
- Labels identify customer-day episodes, so several transactions in the same burst count once. Labels are used in calibration and reporting only. Legitimate large payments, travel, device changes and repeated payments can generate alerts.
- A hit means the assigned customer-day matches a simulated episode. The representative transaction may be another event that day. These results apply to the synthetic backtest. They do not establish expected performance on bank data.

## Files

| Path | Purpose |
|---|---|
| `simulator.py` | Seeded population, transaction patterns and simulated episode labels |
| `sql/history.sql` | Customer lookbacks and burst aggregates |
| `sql/monitor.sql` | Signal scoring and previous-transaction benchmark |
| `sql/queue.sql` | Daily case grouping, queue ranking and capacity |
| `output/transactions.csv` | Source dataset reloaded into SQLite for monitoring |
| `output/scored_transactions.csv` | All 10,000 transaction IDs with risk scores and individual flags |
| `output/simulation_labels.csv` | Separate scenario labels for calibration and evaluation |
| `output/cases.csv` | Ranked cases, assignment status and reason codes |
| `output/evidence.csv` | Feature values for each assigned case's representative transaction |
| `output/summary.json` | Calibration sweep, holdout metrics, and per-scenario results |

Transaction and customer identifiers are generated. IP addresses are from documentation ranges.
