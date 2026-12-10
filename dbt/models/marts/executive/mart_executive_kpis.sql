{{ config(materialized='table') }}

SELECT
    'retail_gross_sales' AS metric_name,
    SUM(gross_sales)::NUMERIC AS metric_value,
    'GBP'::TEXT AS metric_unit,
    'real'::TEXT AS data_origin
FROM {{ ref('mart_sales_daily') }}

UNION ALL

SELECT 'retail_net_merchandise_sales',
    SUM(net_merchandise_sales), 'GBP', 'real'
FROM {{ ref('mart_sales_daily') }}

UNION ALL

SELECT 'retail_net_transaction_value',
    SUM(net_transaction_value), 'GBP', 'real'
FROM {{ ref('mart_sales_daily') }}

UNION ALL

SELECT 'retail_sales_orders',
    COUNT(DISTINCT invoice_no), 'orders', 'real'
FROM {{ ref('int_retail_enriched') }}
WHERE transaction_type = 'SALE'

UNION ALL

SELECT 'retail_known_customers',
    COUNT(DISTINCT customer_key), 'customers', 'real'
FROM {{ ref('int_retail_enriched') }}
WHERE transaction_type = 'SALE'
    AND customer_key <> 0

UNION ALL

SELECT 'inventory_closing_units',
    SUM(closing_quantity), 'units', 'synthetic'
FROM {{ ref('mart_inventory_warehouse') }}

UNION ALL

SELECT 'inventory_capacity_utilization',
    ROUND(100.0 * SUM(closing_quantity)
        / NULLIF(SUM(capacity), 0), 2),
    'percent', 'synthetic'
FROM {{ ref('mart_inventory_warehouse') }}

UNION ALL

SELECT 'logistics_completed_shipments',
    SUM(shipments), 'shipments', 'synthetic'
FROM {{ ref('mart_logistics_monthly') }}

UNION ALL

SELECT 'logistics_on_time_rate',
    ROUND(100.0 * SUM(on_time_shipments)
        / NULLIF(SUM(shipments), 0), 2),
    'percent', 'synthetic'
FROM {{ ref('mart_logistics_monthly') }}

UNION ALL

SELECT 'logistics_shipping_cost',
    SUM(shipping_cost), 'GBP', 'synthetic'
FROM {{ ref('mart_logistics_monthly') }}

UNION ALL

SELECT 'finance_simulated_expenses',
    SUM(simulated_expenses), 'GBP', 'synthetic'
FROM {{ ref('mart_finance_monthly') }}

UNION ALL

SELECT 'finance_other_income',
    SUM(simulated_other_income), 'GBP', 'synthetic'
FROM {{ ref('mart_finance_monthly') }}

UNION ALL

SELECT 'procurement_purchase_orders',
    SUM(purchase_orders), 'orders', 'synthetic'
FROM {{ ref('mart_procurement_monthly') }}

UNION ALL

SELECT 'procurement_ordered_value',
    SUM(ordered_value), 'GBP', 'synthetic'
FROM {{ ref('mart_procurement_monthly') }}

UNION ALL

SELECT 'procurement_outstanding_value',
    SUM(outstanding_value), 'GBP', 'synthetic'
FROM {{ ref('mart_procurement_monthly') }}
