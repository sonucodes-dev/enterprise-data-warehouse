{{ config(materialized='table') }}

SELECT
    country_key,
    country_name,
    COUNT(DISTINCT invoice_no) AS sales_orders,
    COUNT(DISTINCT customer_key)
        FILTER (WHERE customer_key <> 0) AS known_customers,
    SUM(quantity) AS units_sold,
    SUM(line_amount) AS gross_sales,
    ROUND(
        SUM(line_amount)
        / NULLIF(COUNT(DISTINCT invoice_no), 0), 2
    ) AS average_order_value,
    'real'::TEXT AS data_origin
FROM {{ ref('int_retail_enriched') }}
WHERE transaction_type = 'SALE'
GROUP BY country_key, country_name
