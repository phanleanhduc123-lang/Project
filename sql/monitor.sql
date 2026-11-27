-- Compare each transaction with the immediately preceding transaction of the same customer.
WITH previous AS (
    SELECT *,
           LAG(ts) OVER history AS previous_ts,
           LAG(device) OVER history AS previous_device,
           LAG(ip) OVER history AS previous_ip,
           LAG(city) OVER history AS previous_city,
           LAG(channel) OVER history AS previous_channel
    FROM transactions
    WINDOW history AS (PARTITION BY customer_id ORDER BY ts, transaction_id)
),
signals AS (
    SELECT *,
           COALESCE(device <> previous_device, 0) AS device_changed,
           COALESCE(ip <> previous_ip, 0) AS ip_changed,
           COALESCE(city <> previous_city, 0) AS city_changed,
           COALESCE(channel <> previous_channel, 0) AS channel_changed,
           COALESCE(ts - previous_ts <= :velocity_seconds, 0) AS rapid_repeat,
           amount_vnd >= :high_amount_vnd AS high_amount
    FROM previous
),
scored AS (
    SELECT *,
           2 * device_changed + ip_changed + 2 * city_changed
             + channel_changed + 2 * rapid_repeat + 2 * high_amount AS risk_score
    FROM signals
)
SELECT transaction_id, customer_id, ts, amount_vnd, device, ip, city, channel,
       device_changed, ip_changed, city_changed, channel_changed,
       rapid_repeat, high_amount, risk_score,
       CASE WHEN risk_score >= :high_threshold THEN 'High'
            WHEN risk_score >= :review_threshold THEN 'Review'
            ELSE 'None' END AS severity
FROM scored
ORDER BY ts, transaction_id;
