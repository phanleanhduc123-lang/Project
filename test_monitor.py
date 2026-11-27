import sqlite3
import unittest
from contextlib import closing

from run import BASE_TS, DAY, build_scores, queue


class MonitoringTests(unittest.TestCase):
    def test_features_exclude_future_events_even_when_timestamps_match(self):
        timestamp = BASE_TS + DAY
        history = [(key, 1, timestamp - 1000 + key, 500_000, "A", "I", "Hanoi", "Mobile")
                   for key in range(1, 6)]
        events = [
            (6, 1, timestamp, 4_000_000, "X", "J", "Da Nang", "Web"),
            (7, 2, timestamp, 100, "X", "J", "Da Nang", "Web"),
            (8, 1, timestamp, 100, "X", "J", "Da Nang", "Web"),
        ]
        with closing(sqlite3.connect(":memory:")) as connection:
            build_scores(connection, list(reversed(history + events)))
            rows = {row["transaction_id"]: row for row in connection.execute("SELECT * FROM scored")}
            self.assertEqual(rows[6]["count_30d"], 5)
            self.assertEqual(rows[6]["avg_amount_30d"], 500_000)
            self.assertEqual(rows[6]["new_device"], 1)
            self.assertEqual(rows[6]["shared_device"], 0)
            self.assertEqual(rows[7]["new_device"], 0)
            self.assertEqual(rows[7]["shared_device"], 1)
            self.assertEqual(rows[8]["new_device"], 0)
            self.assertEqual(rows[8]["shared_device"], 1)

    def test_queue_deduplicates_before_enforcing_daily_capacity(self):
        events = [
            (1, 1, BASE_TS + DAY, 12_000_000, "A", "I", "Hanoi", "Mobile"),
            (2, 1, BASE_TS + DAY + 60, 12_000_000, "B", "J", "Hanoi", "Web"),
            (3, 2, BASE_TS + DAY + 120, 12_000_000, "C", "K", "Hanoi", "Mobile"),
            (4, 2, BASE_TS + 2 * DAY, 12_000_000, "C", "K", "Hanoi", "Mobile"),
        ]
        with closing(sqlite3.connect(":memory:")) as connection:
            build_scores(connection, events)
            cases = queue(connection, 1, 3, threshold=2, capacity=1, baseline=True)
        self.assertEqual([case["transaction_id"] for case in cases], [2, 3, 4])
        self.assertEqual([case["scored_events"] for case in cases], [2, 1, 1])
        self.assertEqual([case["assigned"] for case in cases], [1, 0, 1])


if __name__ == "__main__":
    unittest.main()
