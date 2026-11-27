-- All lookbacks end immediately before the current event (ts, transaction_id).
WITH ordered AS (
    SELECT *, LAG(ts) OVER customer_time AS previous_ts,
           LAG(device) OVER customer_time AS previous_device,
           LAG(ip) OVER customer_time AS previous_ip,
           LAG(city) OVER customer_time AS previous_city,
           LAG(channel) OVER customer_time AS previous_channel
    FROM transactions
    WINDOW customer_time AS (PARTITION BY customer_id ORDER BY ts, transaction_id)
),
features AS (
    SELECT t.*,
           h.count_30d, h.avg_amount_30d, h.seen_device, h.seen_ip,
           h.seen_city, h.seen_channel, h.sum_10m, h.count_10m
    FROM ordered t
    JOIN history h USING (transaction_id)
),
signals AS (
    SELECT *,
           count_30d >= 5 AND device <> '' AND seen_device = 0 AS new_device,
           count_30d >= 5 AND ip <> '' AND seen_ip = 0 AS new_ip,
           count_30d >= 5 AND seen_city = 0 AS new_city,
           count_30d >= 5 AND seen_channel = 0 AS new_channel,
           count_30d >= 5 AND amount_vnd >= 4 * avg_amount_30d
               AND amount_vnd >= 3000000 AS amount_outlier,
           count_10m >= 2 AND sum_10m + amount_vnd >= 3500000 AS burst,
           EXISTS (
               SELECT 1 FROM transactions d
               WHERE f.device <> '' AND d.device = f.device AND d.customer_id <> f.customer_id
                 AND d.ts >= f.ts - 86400
                 AND (d.ts, d.transaction_id) < (f.ts, f.transaction_id)
           ) AS shared_device,
           channel = 'ATM' AND amount_vnd >= 3000000 AND EXISTS (
               SELECT 1 FROM transactions p WHERE p.customer_id = f.customer_id
                 AND p.channel IN ('E-commerce','POS','iPOS') AND p.amount_vnd <= 100000
                 AND p.ts >= f.ts - 1200 AND (p.ts,p.transaction_id) < (f.ts,f.transaction_id)
           ) AS cross_channel_cashout,
           beneficiary <> '' AND EXISTS (
               SELECT 1 FROM transactions b WHERE b.beneficiary = f.beneficiary
                 AND b.customer_id <> f.customer_id AND b.ts >= f.ts - 86400
                 AND (b.ts,b.transaction_id) < (f.ts,f.transaction_id)
           ) AS linked_beneficiary
    FROM features f
)
SELECT *,
       2 * new_device + new_ip + 2 * new_city + new_channel
       + 3 * amount_outlier + 4 * burst + 4 * shared_device + 6 * cross_channel_cashout + 4 * linked_beneficiary AS risk_score,
       2 * COALESCE(device <> previous_device, 0) + COALESCE(ip <> previous_ip, 0)
       + 2 * COALESCE(city <> previous_city, 0) + COALESCE(channel <> previous_channel, 0)
       + 2 * COALESCE(ts - previous_ts <= 300, 0)
       + 2 * (amount_vnd >= 10000000) AS baseline_score
FROM signals
ORDER BY ts, transaction_id;
