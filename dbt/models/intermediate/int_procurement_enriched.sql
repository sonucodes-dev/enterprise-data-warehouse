{{ config(materialized='view') }}

SELECT f.*, d.full_date AS order_date, d.year_month,
    p.stock_code, p.product_description,
    s.supplier_id, s.supplier_name, s.reliability_score,
    w.warehouse_id, w.city AS warehouse_city,
    CASE WHEN f.actual_date_key IS NOT NULL
        THEN 1 ELSE 0 END AS received_order_flag,
    CASE WHEN f.is_on_time IS TRUE
        THEN 1 ELSE 0 END AS on_time_order_flag,
    CASE WHEN f.order_status = 'CANCELLED'
        THEN 0 ELSE f.ordered_quantity
    END AS active_ordered_quantity
FROM {{ ref('stg_fact_procurement') }} f
JOIN {{ ref('stg_dim_date') }} d
    ON f.order_date_key = d.date_key
JOIN {{ ref('stg_dim_product') }} p
    ON f.product_key = p.product_key
JOIN {{ ref('stg_dim_supplier') }} s
    ON f.supplier_key = s.supplier_key
JOIN {{ ref('stg_dim_warehouse') }} w
    ON f.warehouse_key = w.warehouse_key
