from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
DBT = ROOT / "dbt"
OUT = DBT / "models/marts"

models = {

"sales/mart_sales_daily": """
SELECT
    full_date,
    COUNT(*) AS transaction_lines,
    COUNT(DISTINCT invoice_no)
        FILTER (WHERE transaction_type = 'SALE') AS sales_orders,
    COUNT(DISTINCT customer_key)
        FILTER (WHERE transaction_type = 'SALE'
            AND customer_key <> 0) AS known_customers,
    SUM(merchandise_sales_value) AS gross_sales,
    SUM(merchandise_cancellation_value) AS cancellation_value,
    SUM(merchandise_sales_value + merchandise_cancellation_value)
        AS net_merchandise_sales,
    SUM(line_amount) AS net_transaction_value,
    SUM(CASE WHEN transaction_type = 'SALE'
        THEN quantity ELSE 0 END) AS units_sold,
    'real'::TEXT AS data_origin
FROM {{ ref('int_retail_enriched') }}
GROUP BY full_date
""",

"sales/mart_sales_monthly": """
SELECT
    year_month,
    COUNT(*) AS transaction_lines,
    COUNT(DISTINCT invoice_no)
        FILTER (WHERE transaction_type = 'SALE') AS sales_orders,
    COUNT(DISTINCT customer_key)
        FILTER (WHERE transaction_type = 'SALE'
            AND customer_key <> 0) AS known_customers,
    SUM(merchandise_sales_value) AS gross_sales,
    SUM(merchandise_cancellation_value) AS cancellation_value,
    SUM(merchandise_sales_value + merchandise_cancellation_value)
        AS net_merchandise_sales,
    SUM(line_amount) AS net_transaction_value,
    'real'::TEXT AS data_origin
FROM {{ ref('int_retail_enriched') }}
GROUP BY year_month
""",

"sales/mart_sales_product": """
SELECT
    product_key,
    stock_code,
    product_description,
    COUNT(DISTINCT invoice_no) AS sales_orders,
    SUM(quantity) AS units_sold,
    SUM(line_amount) AS gross_sales,
    DENSE_RANK() OVER (
        ORDER BY SUM(line_amount) DESC
    ) AS sales_rank,
    'real'::TEXT AS data_origin
FROM {{ ref('int_retail_enriched') }}
WHERE transaction_type = 'SALE'
GROUP BY product_key, stock_code, product_description
""",

"sales/mart_sales_country": """
SELECT
    country_key,
    country_name,
    COUNT(DISTINCT invoice_no) AS sales_orders,
    COUNT(DISTINCT customer_key)
        FILTER (WHERE customer_key <> 0) AS known_customers,
    SUM(quantity) AS units_sold,
    SUM(line_amount) AS gross_sales,
    ROUND(
        SUM(line_amount)
        / NULLIF(COUNT(DISTINCT invoice_no), 0), 2
    ) AS average_order_value,
    'real'::TEXT AS data_origin
FROM {{ ref('int_retail_enriched') }}
WHERE transaction_type = 'SALE'
GROUP BY country_key, country_name
""",

"inventory/mart_inventory_stock": """
SELECT *
FROM {{ ref('int_inventory_balance') }}
""",

"inventory/mart_inventory_warehouse": """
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
""",

"inventory/mart_inventory_monthly": """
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
""",

"logistics/mart_logistics_monthly": """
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
""",

"logistics/mart_logistics_carrier": """
SELECT
    carrier_key,
    carrier_id,
    carrier_name,
    service_type,
    transport_mode,
    COUNT(*) AS shipments,
    SUM(on_time_flag) AS on_time_shipments,
    SUM(late_flag) AS late_shipments,
    SUM(shipping_cost_gbp) AS shipping_cost,
    ROUND(AVG(shipping_cost_gbp), 2)
        AS average_shipment_cost,
    ROUND(AVG(delivery_duration_hours), 2)
        AS average_delivery_hours,
    ROUND(100.0 * SUM(on_time_flag)
        / NULLIF(COUNT(*), 0), 2) AS on_time_rate_pct,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_shipments_enriched') }}
GROUP BY carrier_key, carrier_id, carrier_name,
    service_type, transport_mode
""",

"logistics/mart_logistics_country": """
SELECT
    country_key,
    destination_country,
    shipment_category,
    COUNT(*) AS shipments,
    SUM(on_time_flag) AS on_time_shipments,
    SUM(late_flag) AS late_shipments,
    SUM(shipping_cost_gbp) AS shipping_cost,
    ROUND(AVG(delivery_duration_hours), 2)
        AS average_delivery_hours,
    ROUND(100.0 * SUM(on_time_flag)
        / NULLIF(COUNT(*), 0), 2) AS on_time_rate_pct,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_shipments_enriched') }}
GROUP BY country_key, destination_country,
    shipment_category
""",

"finance/mart_finance_monthly": """
SELECT
    year_month,
    COUNT(*) AS transaction_count,
    SUM(income_amount) AS simulated_other_income,
    SUM(expense_amount) AS simulated_expenses,
    SUM(signed_amount) AS net_ledger_amount,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_finance_enriched') }}
GROUP BY year_month
""",

"finance/mart_finance_department": """
SELECT
    department,
    transaction_type,
    account_type,
    COUNT(*) AS transaction_count,
    SUM(income_amount) AS income_amount,
    SUM(expense_amount) AS expense_amount,
    SUM(signed_amount) AS net_ledger_amount,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_finance_enriched') }}
GROUP BY department, transaction_type, account_type
""",

"procurement/mart_procurement_monthly": """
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
""",

"procurement/mart_procurement_supplier": """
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
""",

"procurement/mart_procurement_status": """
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
""",

"executive/mart_executive_kpis": """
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
"""
}

keys = {
    "mart_sales_daily": ["full_date"],
    "mart_sales_monthly": ["year_month"],
    "mart_sales_product": ["product_key"],
    "mart_sales_country": ["country_key"],
    "mart_inventory_stock": ["warehouse_key", "product_key"],
    "mart_inventory_warehouse": ["warehouse_key"],
    "mart_inventory_monthly": ["year_month", "warehouse_key"],
    "mart_logistics_monthly": ["year_month"],
    "mart_logistics_carrier": ["carrier_key"],
    "mart_logistics_country": ["country_key"],
    "mart_finance_monthly": ["year_month"],
    "mart_finance_department": ["department", "transaction_type", "account_type"],
    "mart_procurement_monthly": ["year_month"],
    "mart_procurement_supplier": ["supplier_key"],
    "mart_procurement_status": ["order_status"],
    "mart_executive_kpis": ["metric_name"]
}

schema = []
custom_tests = 0

for path, sql in models.items():
    file = OUT / f"{path}.sql"
    file.parent.mkdir(parents=True, exist_ok=True)

    file.write_text(
        "{{ config(materialized='table') }}\n\n"
        + sql.strip() + "\n",
        encoding="utf-8"
    )

    name = file.stem
    grain = keys[name]

    columns = [
        {
            "name": key,
            "data_tests": (
                ["not_null", "unique"]
                if len(grain) == 1 else ["not_null"]
            )
        }
        for key in grain
    ]

    origins = (
        ["real", "synthetic"]
        if name == "mart_executive_kpis"
        else ["real"]
        if path.startswith("sales/")
        else ["synthetic"]
    )

    columns.append({
        "name": "data_origin",
        "data_tests": [
            "not_null",
            {"accepted_values": {
                "arguments": {"values": origins}
            }}
        ]
    })

    if len(grain) > 1:
        group = ", ".join(grain)
        sql_test = (
            f"SELECT {group}\n"
            f"FROM {{{{ ref('{name}') }}}}\n"
            f"GROUP BY {group}\n"
            "HAVING COUNT(*) > 1\n"
        )

        (DBT / "tests" / f"assert_{name}_grain.sql").write_text(
            sql_test, encoding="utf-8"
        )
        custom_tests += 1

    schema.append({
        "name": name,
        "description": (
            name.replace("_", " ").title()
            + ". Grain: " + ", ".join(grain)
        ),
        "columns": columns
    })

    print(f"Created: {name}")

(OUT / "marts.yml").write_text(
    yaml.safe_dump(
        {"version": 2, "models": schema},
        sort_keys=False
    ),
    encoding="utf-8"
)

tests = {
    "assert_mart_sales_total":
        "SELECT SUM(gross_sales) FROM {{ ref('mart_sales_daily') }} HAVING SUM(gross_sales) IS DISTINCT FROM 20108995.40",

    "assert_mart_inventory_total":
        "SELECT SUM(closing_quantity) FROM {{ ref('mart_inventory_warehouse') }} HAVING SUM(closing_quantity) IS DISTINCT FROM 278058",

    "assert_mart_shipment_total":
        "SELECT SUM(shipments) FROM {{ ref('mart_logistics_monthly') }} HAVING SUM(shipments) IS DISTINCT FROM 30000",

    "assert_mart_finance_total":
        "SELECT SUM(net_ledger_amount) FROM {{ ref('mart_finance_monthly') }} HAVING SUM(net_ledger_amount) IS DISTINCT FROM -46405492.03",

    "assert_mart_procurement_total":
        "SELECT SUM(purchase_orders) FROM {{ ref('mart_procurement_monthly') }} HAVING SUM(purchase_orders) IS DISTINCT FROM 50000",

    "assert_mart_executive_values":
        "SELECT * FROM {{ ref('mart_executive_kpis') }} WHERE metric_value IS NULL",

    "assert_mart_executive_count":
        "SELECT COUNT(*) FROM {{ ref('mart_executive_kpis') }} HAVING COUNT(*) <> 15"
}

for name, sql in tests.items():
    (DBT / "tests" / f"{name}.sql").write_text(
        sql + "\n", encoding="utf-8"
    )

generic_tests = sum(
    len(column["data_tests"])
    for model in schema
    for column in model["columns"]
)

print("-" * 65)
print(f"Business marts: {len(models)}")
print(f"Generic tests: {generic_tests}")
print(f"Custom tests: {custom_tests + len(tests)}")
print("Business intelligence mart generation completed.")
