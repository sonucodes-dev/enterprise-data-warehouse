{{ config(materialized='view') }}

SELECT f.*, d.full_date, d.year_month,
    p.stock_code, p.product_description,
    w.warehouse_id, w.city, w.region,
    GREATEST(f.quantity_change, 0) AS inbound_quantity,
    GREATEST(-f.quantity_change, 0) AS outbound_quantity,
    CASE WHEN f.movement_type = 'DAMAGE'
        THEN ABS(f.quantity_change) * f.unit_cost
        ELSE 0 END AS damage_value
FROM {{ ref('stg_fact_inventory_movements') }} f
JOIN {{ ref('stg_dim_date') }} d USING (date_key)
JOIN {{ ref('stg_dim_product') }} p USING (product_key)
JOIN {{ ref('stg_dim_warehouse') }} w USING (warehouse_key)
