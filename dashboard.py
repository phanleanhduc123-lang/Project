"""Render a self-contained review dashboard from the backtest outputs."""
import json
from html import escape


def render_dashboard(cases, summary, sample=False):
    baseline = summary["baseline_holdout"]
    holdout = summary["holdout"]
    metrics = [
        ("Transactions", f'{summary["transactions"]:,}'),
        ("Assigned cases", f'{holdout["assigned"]:,}'),
        ("Holdout precision", f'{holdout["precision"]:.1%}' if holdout["precision"] is not None else "N/A"),
        ("Holdout recall", f'{holdout["recall"]:.1%}' if holdout["recall"] is not None else "N/A"),
    ]
    cards = "".join(f"<div><span>{label}</span><strong>{value}</strong></div>"
                    for label, value in metrics)
    comparisons = "".join(
        f"<tr><th scope='row'>{escape(name.replace('_', ' ').title())}</th>"
        f"<td>{stats['total']}</td><td>{baseline['scenarios'][name]['detected']}</td>"
        f"<td>{stats['detected']}</td></tr>"
        for name, stats in holdout["scenarios"].items()
    )
    fields = ("ts", "queue_rank", "customer_id", "transaction_id",
              "amount_vnd", "risk_score", "reasons", "assigned")
    data = json.dumps([{key: row[key] for key in fields} for row in cases],
                      separators=(",", ":")).replace("<", "\\u003c")
    subtitle = "Synthetic backtest · 30-day holdout · UTC"
    if sample:
        subtitle += " · Queue preview shows the first UTC day"
    return """<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Transaction risk monitoring</title>
<style>
:root{font:16px system-ui;color:#132329;background:#f2f6f5}
body{margin:0}header{background:#102d33;color:white;padding:2rem max(5%,calc((100% - 1100px)/2))}
main{max-width:1100px;margin:auto;padding:1.5rem 5% 3rem}
h1,h2{margin:.2rem 0 .75rem}header p{color:#c5e4de}
.cards{display:grid;grid-template-columns:repeat(auto-fit,minmax(155px,1fr));gap:1rem}
.cards div,section{background:white;border:1px solid #dce7e2;border-radius:10px;padding:1.1rem}
strong{display:block;color:#075e4e;font-size:1.8rem;margin-top:.3rem}section{margin-top:1rem}
table{width:100%;border-collapse:collapse;text-align:left}
td,th{padding:.55rem;border-bottom:1px solid #edf1ef}
thead{background:#edf6f3}.scroll{overflow:auto}
label{display:inline-block;margin:.25rem 1rem .5rem 0}select,input{font:inherit;padding:.25rem}
small{color:#3d555a}summary{cursor:pointer}pre{margin:0;white-space:pre-wrap}
</style>
<header><h1>Transaction Risk Monitoring</h1>
<p>""" + subtitle + """</p></header>
<main>
<div class="cards">""" + cards + """</div>
<section><h2>Detection by scenario</h2>
<div class="scroll"><table><thead><tr><th>Scenario</th><th>Simulated cases</th>
<th>Previous-event rules</th><th>Behavioral rules</th></tr></thead>
<tbody>""" + comparisons + """</tbody></table></div></section>
<section><h2>Investigation queue</h2>
<label>UTC date <select id="date"><option value="">All dates</option></select></label>
<label>Status <select id="status"><option value="">All cases</option>
<option value="1" selected>Assigned</option><option value="0">Overflow</option></select></label>
<label>Customer ID <input id="customer" inputmode="numeric" placeholder="Any"></label>
<p id="count" aria-live="polite"></p>
<div class="scroll"><table><thead><tr><th>Date</th><th>Rank</th><th>Customer</th>
<th>Transaction</th><th>VND</th><th>Score</th><th>Signals</th></tr></thead>
<tbody id="queue"></tbody></table></div>
</section></main>
<script type="application/json" id="data">""" + data + """</script>
<script>
const rows = JSON.parse(document.querySelector('#data').textContent);
const date = document.querySelector('#date');
const status = document.querySelector('#status');
const customer = document.querySelector('#customer');
for (const day of new Set(rows.map(row => row.ts.slice(0, 10)))) {
  date.add(new Option(day, day));
}
function render() {
  const id = customer.value.trim();
  const filtered = rows.filter(row => (!date.value || row.ts.startsWith(date.value))
    && (!status.value || String(row.assigned) === status.value)
    && (!id || String(row.customer_id) === id));
  document.querySelector('#count').textContent = filtered.length + ' cases';
  const table = document.querySelector('#queue');
  table.replaceChildren();
  for (const row of filtered) {
    const line = table.insertRow();
    const values = [row.ts.slice(0, 10), row.queue_rank, row.customer_id,
      row.transaction_id, row.amount_vnd.toLocaleString('vi-VN'), row.risk_score,
      row.reasons.replaceAll('_', ' ').replaceAll('|', ', ')];
    for (const value of values) line.insertCell().textContent = value;
  }
}
for (const control of [date, status, customer]) control.addEventListener('input', render);
render();
</script>
</html>
"""
