# Transaction Risk Monitoring | SQL & Python

This portfolio project simulates a bank's daily transaction-monitoring workflow. It scores **29,398 synthetic transactions** from 500 customers, groups unusual activity into daily cases, ranks them against a review-capacity limit, and backtests the results against a previous-transaction baseline.

## Results

Seed 42, 30-day holdout, 12 cases per day. Both methods use the same transactions, labels and queue rules, with thresholds selected separately on the calibration period.

| Holdout result | Previous-transaction baseline | Behavioral rules |
|---|---:|---:|
| Candidate cases | 1,001 | 659 |
| Assigned within capacity | 360 | 360 |
| Simulated risk cases detected | 101 | 198 |
| Precision | 28.06% | 55.00% |
| Recall | 35.82% | 70.21% |

The behavioral rules picked up **63 of 66 rapid-abuse cases** and **75 of 89 shared-device cases**. They detected **60 of 79 account-takeover cases**, versus 79 for the baseline, and missed all 48 low-signal cases within the capped queue. With no cap, they would have caught 227 cases, so the queue limit accounts for 29 of the 84 missed cases at the selected threshold. With a six-case daily cap and a separately calibrated threshold, the pipeline assigned 175 cases and detected 142 (81.14% precision, 50.35% recall).

## Run the project

Use Python 3.10+ with SQLite 3.30+. No third-party libraries are required.

```bash
python run.py
python run.py --capacity 6 --out output/capacity-6
python -m unittest -v
```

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
| `output/cases.csv` | Ranked cases, assignment status and reason codes |
| `output/evidence.csv` | Feature values for each assigned case's representative transaction |
| `output/summary.json` | Calibration sweep, holdout metrics, and per-scenario results |

Transaction and customer identifiers are generated. IP addresses are from documentation ranges.
