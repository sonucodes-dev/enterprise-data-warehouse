{{ config(materialized='view') }}

WITH opening AS (
    SELECT warehouse_key, product_key,
        SUM(opening_quantity) AS opening_quantity
    FROM {{ ref('stg_fact_opening_inventory') }}
    GROUP BY warehouse_key, product_key
),
movements AS (
    SELECT warehouse_key, product_key,
        SUM(quantity_change) AS net_quantity_change,
        SUM(GREATEST(quantity_change, 0)) AS inbound_quantity,
        SUM(GREATEST(-quantity_change, 0)) AS outbound_quantity
    FROM {{ ref('stg_fact_inventory_movements') }}
    GROUP BY warehouse_key, product_key
),
balances AS (
    SELECT
        COALESCE(o.warehouse_key, m.warehouse_key) AS warehouse_key,
        COALESCE(o.product_key, m.product_key) AS product_key,
        COALESCE(o.opening_quantity, 0) AS opening_quantity,
        COALESCE(m.inbound_quantity, 0) AS inbound_quantity,
        COALESCE(m.outbound_quantity, 0) AS outbound_quantity,
        COALESCE(m.net_quantity_change, 0) AS net_quantity_change,
        COALESCE(o.opening_quantity, 0)
            + COALESCE(m.net_quantity_change, 0) AS closing_quantity
    FROM opening o
    FULL OUTER JOIN movements m
        ON o.warehouse_key = m.warehouse_key
        AND o.product_key = m.product_key
)
SELECT b.*, p.stock_code, p.product_description,
    w.warehouse_id, w.city, w.region,
    'synthetic'::TEXT AS data_origin
FROM balances b
JOIN {{ ref('stg_dim_product') }} p USING (product_key)
JOIN {{ ref('stg_dim_warehouse') }} w USING (warehouse_key)
