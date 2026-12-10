{{ config(materialized='table') }}

SELECT
    product_key,
    stock_code,
    product_description,
    COUNT(DISTINCT invoice_no) AS sales_orders,
    SUM(quantity) AS units_sold,
    SUM(line_amount) AS gross_sales,
    DENSE_RANK() OVER (
        ORDER BY SUM(line_amount) DESC
    ) AS sales_rank,
    'real'::TEXT AS data_origin
FROM {{ ref('int_retail_enriched') }}
WHERE transaction_type = 'SALE'
GROUP BY product_key, stock_code, product_description
