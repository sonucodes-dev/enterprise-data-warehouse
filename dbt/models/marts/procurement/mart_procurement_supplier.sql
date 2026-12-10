{{ config(materialized='table') }}

SELECT
    supplier_key,
    supplier_id,
    supplier_name,
    reliability_score,
    COUNT(*) AS purchase_orders,
    SUM(received_order_flag) AS received_orders,
    SUM(on_time_order_flag) AS on_time_orders,
    SUM(ordered_value) AS ordered_value,
    SUM(accepted_value) AS accepted_value,
    SUM(outstanding_value) AS outstanding_value,
    SUM(received_quantity) AS received_quantity,
    SUM(rejected_quantity) AS rejected_quantity,
    ROUND(AVG(actual_lead_time_days), 2)
        AS average_lead_time_days,
    ROUND(100.0 * SUM(on_time_order_flag)
        / NULLIF(SUM(received_order_flag), 0), 2)
        AS on_time_rate_pct,
    ROUND(100.0 * SUM(rejected_quantity)
        / NULLIF(SUM(received_quantity), 0), 2)
        AS rejection_rate_pct,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_procurement_enriched') }}
GROUP BY supplier_key, supplier_id,
    supplier_name, reliability_score
