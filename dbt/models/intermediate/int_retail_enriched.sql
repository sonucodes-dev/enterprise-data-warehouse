{{ config(materialized='view') }}

SELECT f.*, d.full_date, d.year_number,
    d.month_number, d.year_month,
    p.stock_code, p.product_description,
    c.customer_id, co.country_name, co.is_uk,
    CASE WHEN f.transaction_type = 'SALE'
        THEN f.line_amount ELSE 0
    END AS merchandise_sales_value,
    CASE WHEN f.transaction_type = 'CANCELLATION'
        AND f.product_type = 'MERCHANDISE'
        THEN f.line_amount ELSE 0
    END AS merchandise_cancellation_value
FROM {{ ref('stg_fact_retail_sales') }} f
JOIN {{ ref('stg_dim_date') }} d USING (date_key)
JOIN {{ ref('stg_dim_product') }} p USING (product_key)
JOIN {{ ref('stg_dim_customer') }} c USING (customer_key)
JOIN {{ ref('stg_dim_country') }} co USING (country_key)
