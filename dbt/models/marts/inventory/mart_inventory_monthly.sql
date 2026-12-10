{{ config(materialized='table') }}

SELECT
    year_month,
    warehouse_key,
    warehouse_id,
    COUNT(*) AS movement_count,
    SUM(inbound_quantity) AS inbound_quantity,
    SUM(outbound_quantity) AS outbound_quantity,
    SUM(quantity_change) AS net_quantity_change,
    SUM(damage_value) AS damage_value,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_inventory_enriched') }}
GROUP BY year_month, warehouse_key, warehouse_id
