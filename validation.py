"""Holdout sensitivity at the same score floor, day boundaries, and staffing level."""
from simulator import CALIBRATION_END, END


def analyze_rules(connection, labels, threshold, capacity, weights, queue, write_csv, out):
    def assigned():
        rows = queue(connection, CALIBRATION_END, END, threshold, capacity)
        return {(r["day"], r["customer_id"]) for r in rows if r["assigned"]}

    full = assigned()
    positive = {key for key in labels if CALIBRATION_END <= key[0] < END}
    results = []
    for rule, weight in weights.items():
        # Column names are fixed in source. Rewind each experiment to identical scores.
        connection.execute("SAVEPOINT sensitivity")
        try:
            connection.execute(f"UPDATE scored SET risk_score = risk_score - ? * {rule}", (weight,))
            reduced = assigned()
        finally:
            connection.execute("ROLLBACK TO sensitivity")
            connection.execute("RELEASE sensitivity")
        results.append(dict(rule=rule, weight=weight, assigned=len(reduced),
                            detected=len(reduced & positive),
                            lost=len((full - reduced) & positive),
                            gained=len((reduced - full) & positive),
                            false_alerts=len(reduced - positive)))
    write_csv(out / "rule_sensitivity.csv", results[0].keys(), results)
    return results
