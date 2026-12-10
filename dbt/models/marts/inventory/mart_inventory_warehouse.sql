{{ config(materialized='table') }}

SELECT
    b.warehouse_key,
    b.warehouse_id,
    b.city,
    w.capacity,
    COUNT(*) AS tracked_products,
    COUNT(*) FILTER (
        WHERE b.closing_quantity = 0
    ) AS zero_stock_products,
    SUM(b.opening_quantity) AS opening_quantity,
    SUM(b.inbound_quantity) AS inbound_quantity,
    SUM(b.outbound_quantity) AS outbound_quantity,
    SUM(b.closing_quantity) AS closing_quantity,
    ROUND(
        100.0 * SUM(b.closing_quantity)
        / NULLIF(w.capacity, 0), 2
    ) AS capacity_utilization_pct,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_inventory_balance') }} b
JOIN {{ ref('stg_dim_warehouse') }} w
    USING (warehouse_key)
GROUP BY
    b.warehouse_key, b.warehouse_id,
    b.city, w.capacity
