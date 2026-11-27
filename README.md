# Multi-channel Transaction Risk Monitoring | SQL & Python

Investigate 10,000 simulated transactions across Mobile Banking (3,261), Internet Banking (1,173), e-commerce (1,985), POS (1,516), iPOS (1,133) and ATM (932). Cards and QR are payment instruments. iPOS represents an in-store acceptance terminal. Digital transfers have beneficiaries, purchases have merchants, and physical transactions have terminals. Customer device and IP fields are blank at physical terminals.

**[Download the dataset and offline investigation workspace](examples/dataset.zip)**. Extract the archive and open `investigations.html` in a browser. Select a case to inspect the customer timeline, previous average amount, payee history and prior transactions linked by device or beneficiary. Record a disposition and rationale to reveal the simulated case label. Notes are saved in that browser when local storage is available.

![Holdout detection by scenario](reports/holdout.png)

## Portfolio walkthrough

1. [Inspect three case files](reports/casebook.md), including a legitimate lookalike. Each table uses original transaction IDs and UTC timestamps.
2. [Read the holdout report](reports/review_findings.md) for case recovery, false alerts and nine single-rule sensitivity runs.
3. Open `investigations.html` from the download. Search by representative transaction ID or customer ID, inspect the timeline, then save a disposition. Each revision records its UTC timestamp. Export the review history as JSON for handover.

## Three investigations from the default run

| Representative transaction | Evidence visible to the reviewer | Suggested disposition |
|---|---|---|
| #1111, customer 365 | VND 25,000 online, VND 40,000 at iPOS, then a VND 4 million ATM withdrawal within nine minutes. The customer's five prior transactions averaged VND 593,477. | Escalate for cardholder verification. |
| #6954, customer 443 | VND 629,180 mobile transfer. Customer 118 had used both the same device and the same beneficiary 28 minutes earlier. | Investigate the link across accounts. |
| #1479, customer 337 | VND 15.35 million on Mobile triggered four signals. A prior local POS purchase was VND 16.31 million. Only six historical transactions were available. | Verify the new digital activity before drawing a conclusion. |

## Detection and review

SQL computes all scores against strictly earlier events, with transaction ID breaking timestamp ties. A 30-day customer history provides device, IP, city and channel novelty (2, 1, 2 and 1 points) and amount outliers (3 points, at least four times historical average and VND 3 million). These rules require five prior events. Other signals include three events within 10 minutes totaling VND 3.5 million (4), shared device in 24 hours (4), a common transfer beneficiary across customers in 24 hours (4), and an ATM withdrawal of at least VND 3 million within 20 minutes of a purchase of VND 100,000 or less (6).

The investigation workspace covers all 90 days. A fixed five-point cutoff yields 185 customer-day cases, each represented by its highest scoring transaction. Reviewers can examine subsequent events through the end of the case day. Labels describe simulated customer-day episodes.

The separate capacity backtest uses 30 days for history, 30 for threshold selection and 30 for evaluation. With 12 review slots per day it assigned 221 cases and detected 95 of 130 simulated episodes (42.99% precision, 73.08% recall). It caught all 36 card-testing/cash-out episodes and missed all 20 low-signal episodes in this holdout. Repeated scripted scenarios limit how well these results generalize.

## Reproduce

Python 3.10+ and SQLite 3.30+. Run from the repository root.

```bash
python run.py
python -m unittest -v
```

`simulator.py` generates the CSV and separate scenario labels. `run.py` reloads that CSV into SQLite. The queries in `sql/` calculate historical features, score every record and rank the holdout queue. `investigations.py` assembles the full-period case evidence and embeds it in `review.html`. Generated files are in `output/`. Join `transactions.csv` to `scored_transactions.csv` by transaction ID. Open `investigations.html` for case review and `dashboard.html` for the capacity backtest.
