-- Daily batch queue, analogous to a shift handover. Keep one case per customer/day.
WITH window_scores AS (
    SELECT *, CASE WHEN :baseline THEN baseline_score ELSE risk_score END AS case_score
    FROM scored WHERE ts >= :start_ts AND ts < :end_ts
),
candidates AS (
    SELECT *, (ts - :base_ts) / 86400 AS day
    FROM window_scores
    WHERE case_score >= :threshold
),
customer_cases AS (
    SELECT *,
           COUNT(*) OVER (PARTITION BY customer_id, day) AS scored_events,
           ROW_NUMBER() OVER (
               PARTITION BY customer_id, day
               ORDER BY case_score DESC, ts, transaction_id
           ) AS case_row
    FROM candidates
),
queue AS (
    SELECT *,
           ROW_NUMBER() OVER (
               PARTITION BY day ORDER BY case_score DESC, ts, transaction_id
           ) AS queue_rank
    FROM customer_cases WHERE case_row = 1
)
SELECT day, customer_id, transaction_id, ts, amount_vnd, case_score AS risk_score,
       scored_events, queue_rank, queue_rank <= :capacity AS assigned,
       new_device, new_ip, new_city, new_channel, amount_outlier, burst, shared_device, cross_channel_cashout, linked_beneficiary
FROM queue
ORDER BY day, queue_rank;
