{{ config(materialized='table') }}

SELECT
    order_status,
    COUNT(*) AS purchase_orders,
    SUM(ordered_quantity) AS ordered_quantity,
    SUM(received_quantity) AS received_quantity,
    SUM(accepted_quantity) AS accepted_quantity,
    SUM(outstanding_quantity) AS outstanding_quantity,
    SUM(ordered_value) AS ordered_value,
    SUM(accepted_value) AS accepted_value,
    SUM(outstanding_value) AS outstanding_value,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_procurement_enriched') }}
GROUP BY order_status
