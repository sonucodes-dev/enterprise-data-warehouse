WITH activity AS (
    SELECT DISTINCT
        customer_key,
        DATE_TRUNC('month', full_date)::DATE AS activity_month
    FROM marts.int_retail_enriched
    WHERE transaction_type = 'SALE'
        AND customer_key <> 0
),
cohorts AS (
    SELECT
        customer_key,
        MIN(activity_month) AS cohort_month
    FROM activity
    GROUP BY customer_key
),
sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM cohorts
    GROUP BY cohort_month
),
retention AS (
    SELECT
        c.cohort_month,
        a.activity_month,
        (
            EXTRACT(YEAR FROM a.activity_month)
            - EXTRACT(YEAR FROM c.cohort_month)
        ) * 12
        + EXTRACT(MONTH FROM a.activity_month)
        - EXTRACT(MONTH FROM c.cohort_month)
            AS month_number,
        COUNT(*) AS active_customers
    FROM activity a
    JOIN cohorts c USING (customer_key)
    GROUP BY c.cohort_month, a.activity_month
)
SELECT
    r.*,
    s.cohort_size,
    ROUND(
        100.0 * r.active_customers
        / NULLIF(s.cohort_size, 0), 2
    ) AS retention_rate_pct
FROM retention r
JOIN sizes s USING (cohort_month)
ORDER BY cohort_month, month_number;
