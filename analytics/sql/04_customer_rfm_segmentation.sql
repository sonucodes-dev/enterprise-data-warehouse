WITH reference_date AS (
    SELECT MAX(full_date) + 1 AS as_of_date
    FROM marts.int_retail_enriched
),
rfm AS (
    SELECT
        customer_key,
        customer_id,
        (SELECT as_of_date FROM reference_date)
            - MAX(full_date) AS recency_days,
        COUNT(DISTINCT invoice_no) AS frequency,
        SUM(line_amount) AS monetary_value
    FROM marts.int_retail_enriched
    WHERE transaction_type = 'SALE'
        AND customer_key <> 0
    GROUP BY customer_key, customer_id
),
scores AS (
    SELECT *,
        NTILE(5) OVER (
            ORDER BY recency_days DESC, customer_key
        ) AS r_score,
        NTILE(5) OVER (
            ORDER BY frequency, customer_key
        ) AS f_score,
        NTILE(5) OVER (
            ORDER BY monetary_value, customer_key
        ) AS m_score
    FROM rfm
)
SELECT *,
    r_score + f_score + m_score AS rfm_score,
    CASE
        WHEN r_score >= 4
            AND f_score >= 4
            AND m_score >= 4
            THEN 'CHAMPIONS'
        WHEN f_score >= 4 AND r_score >= 3
            THEN 'LOYAL'
        WHEN r_score = 5 AND f_score <= 2
            THEN 'NEW_OR_RECENT'
        WHEN r_score <= 2 AND f_score >= 3
            THEN 'AT_RISK'
        WHEN r_score <= 2 AND f_score <= 2
            THEN 'HIBERNATING'
        ELSE 'REGULAR'
    END AS customer_segment
FROM scores
ORDER BY rfm_score DESC, customer_key;
