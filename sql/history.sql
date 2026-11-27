CREATE TEMP TABLE history AS
SELECT t.transaction_id,
       COUNT(h.transaction_id) AS count_30d,
       AVG(h.amount_vnd) AS avg_amount_30d,
       COALESCE(MAX(h.device = t.device), 0) AS seen_device,
       COALESCE(MAX(h.ip = t.ip), 0) AS seen_ip,
       COALESCE(MAX(h.city = t.city), 0) AS seen_city,
       COALESCE(MAX(h.channel = t.channel), 0) AS seen_channel,
       COALESCE(SUM(h.amount_vnd) FILTER (WHERE h.ts >= t.ts - 600), 0) AS sum_10m,
       COUNT(h.transaction_id) FILTER (WHERE h.ts >= t.ts - 600) AS count_10m
FROM transactions t
LEFT JOIN transactions h ON h.customer_id = t.customer_id
    AND h.ts >= t.ts - 2592000
    AND (h.ts, h.transaction_id) < (t.ts, t.transaction_id)
GROUP BY t.transaction_id;

CREATE UNIQUE INDEX history_id ON history(transaction_id);
