{{ config(materialized='table') }}

SELECT
    year_month,
    COUNT(*) AS purchase_orders,
    COUNT(*) FILTER (
        WHERE order_status = 'CANCELLED'
    ) AS cancelled_orders,
    SUM(received_order_flag) AS received_orders,
    SUM(on_time_order_flag) AS on_time_orders,
    SUM(ordered_quantity) AS ordered_quantity,
    SUM(active_ordered_quantity) AS active_ordered_quantity,
    SUM(received_quantity) AS received_quantity,
    SUM(accepted_quantity) AS accepted_quantity,
    SUM(rejected_quantity) AS rejected_quantity,
    SUM(outstanding_quantity) AS outstanding_quantity,
    SUM(ordered_value) AS ordered_value,
    SUM(accepted_value) AS accepted_value,
    SUM(outstanding_value) AS outstanding_value,
    ROUND(100.0 * SUM(received_quantity)
        / NULLIF(SUM(active_ordered_quantity), 0), 2)
        AS fulfillment_rate_pct,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_procurement_enriched') }}
GROUP BY year_month
