{{ config(materialized='table') }}

SELECT
    full_date,
    COUNT(*) AS transaction_lines,
    COUNT(DISTINCT invoice_no)
        FILTER (WHERE transaction_type = 'SALE') AS sales_orders,
    COUNT(DISTINCT customer_key)
        FILTER (WHERE transaction_type = 'SALE'
            AND customer_key <> 0) AS known_customers,
    SUM(merchandise_sales_value) AS gross_sales,
    SUM(merchandise_cancellation_value) AS cancellation_value,
    SUM(merchandise_sales_value + merchandise_cancellation_value)
        AS net_merchandise_sales,
    SUM(line_amount) AS net_transaction_value,
    SUM(CASE WHEN transaction_type = 'SALE'
        THEN quantity ELSE 0 END) AS units_sold,
    'real'::TEXT AS data_origin
FROM {{ ref('int_retail_enriched') }}
GROUP BY full_date
