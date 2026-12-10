{{ config(materialized='view') }}

SELECT f.*, d.full_date AS delivery_date, d.year_month,
    w.warehouse_id, w.city AS warehouse_city,
    c.carrier_id, c.carrier_name,
    c.transport_mode, c.service_type,
    co.country_name AS destination_country,
    CASE WHEN co.is_uk THEN 'DOMESTIC'
        ELSE 'INTERNATIONAL' END AS shipment_category,
    CASE WHEN f.is_on_time THEN 1 ELSE 0 END AS on_time_flag,
    CASE WHEN NOT f.is_on_time THEN 1 ELSE 0 END AS late_flag,
    f.shipping_cost_gbp / NULLIF(f.package_count, 0)
        AS cost_per_package
FROM {{ ref('stg_fact_shipments') }} f
JOIN {{ ref('stg_dim_date') }} d
    ON f.delivered_date_key = d.date_key
JOIN {{ ref('stg_dim_warehouse') }} w
    ON f.warehouse_key = w.warehouse_key
JOIN {{ ref('stg_dim_carrier') }} c
    ON f.carrier_key = c.carrier_key
JOIN {{ ref('stg_dim_country') }} co
    ON f.country_key = co.country_key
