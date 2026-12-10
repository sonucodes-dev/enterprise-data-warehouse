{{ config(materialized='table') }}

SELECT
    year_month,
    COUNT(*) AS shipments,
    SUM(on_time_flag) AS on_time_shipments,
    SUM(late_flag) AS late_shipments,
    SUM(total_units) AS shipped_units,
    SUM(package_count) AS total_packages,
    SUM(shipping_cost_gbp) AS shipping_cost,
    ROUND(AVG(delivery_duration_hours), 2)
        AS average_delivery_hours,
    ROUND(100.0 * SUM(on_time_flag)
        / NULLIF(COUNT(*), 0), 2) AS on_time_rate_pct,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_shipments_enriched') }}
GROUP BY year_month
