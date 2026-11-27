import csv
import json
import re
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path

from run import (BASE_TS, DAY, WEIGHTS, analyze_rules, build_scores,
                 calibrate, export_investigations, queue, simulate, write_csv)


class PortfolioRegression(unittest.TestCase):
    def test_default_delivery_and_score_experiments(self):
        rows, labels = simulate(42)
        self.assertEqual(len(rows), 10000)
        self.assertEqual(len({row[0] for row in rows}), len(rows))
        self.assertEqual(len({row[7] for row in rows}), 6)
        with closing(sqlite3.connect(":memory:")) as db, tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            build_scores(db, rows)
            before = {r["transaction_id"]: r["risk_score"] for r in db.execute("SELECT * FROM scored")}
            for row in db.execute("SELECT * FROM scored"):
                self.assertEqual(row["risk_score"], sum(w * row[k] for k, w in WEIGHTS.items()))
            threshold, _ = calibrate(db, labels, 12)
            runs = analyze_rules(db, labels, threshold, 12, WEIGHTS, queue, write_csv, out)
            self.assertEqual(len(runs), len(WEIGHTS))
            self.assertEqual(before, dict(db.execute("SELECT transaction_id,risk_score FROM scored")))
            export_investigations(db, labels, out, 42, WEIGHTS, write_csv)
            html = (out / "investigations.html").read_text()
            cases = json.loads(re.search(r'id="data">(.*?)</script>', html).group(1))
            with (out / "investigations.csv").open() as f:
                self.assertEqual(len(cases), len(list(csv.DictReader(f))))
            for case in cases:
                anchor = next(r for r in case["timeline"] if r["id"] == case["id"])
                self.assertEqual(anchor["score"], before[case["id"]])
                self.assertTrue(all(r["ts"] < BASE_TS + (case["day"] + 1) * DAY for r in case["timeline"]))
                self.assertTrue(all((p["ts"], p["transaction_id"]) < (anchor["ts"], anchor["id"])
                                    for p in case["peers"]))
