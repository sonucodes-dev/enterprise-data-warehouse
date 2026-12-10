from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]
DBT = ROOT / "dbt"
OUT = DBT / "models/intermediate"
OUT.mkdir(parents=True, exist_ok=True)

runner = ROOT / "src/utils/dbt_runner.py"
content = runner.read_text(encoding="utf-8-sig")
setting = 'environment["DBT_ENGINE_MANAGE_STATE"] = "false"'

if setting not in content:
    content = content.replace(
        "environment = os.environ.copy()",
        "environment = os.environ.copy()\n" + setting,
        1
    )
    runner.write_text(content, encoding="utf-8")

models = {
    "int_retail_enriched": """
SELECT f.*, d.full_date, d.year_number,
    d.month_number, d.year_month,
    p.stock_code, p.product_description,
    c.customer_id, co.country_name, co.is_uk,
    CASE WHEN f.transaction_type = 'SALE'
        THEN f.line_amount ELSE 0
    END AS merchandise_sales_value,
    CASE WHEN f.transaction_type = 'CANCELLATION'
        AND f.product_type = 'MERCHANDISE'
        THEN f.line_amount ELSE 0
    END AS merchandise_cancellation_value
FROM {{ ref('stg_fact_retail_sales') }} f
JOIN {{ ref('stg_dim_date') }} d USING (date_key)
JOIN {{ ref('stg_dim_product') }} p USING (product_key)
JOIN {{ ref('stg_dim_customer') }} c USING (customer_key)
JOIN {{ ref('stg_dim_country') }} co USING (country_key)
""",

    "int_inventory_enriched": """
SELECT f.*, d.full_date, d.year_month,
    p.stock_code, p.product_description,
    w.warehouse_id, w.city, w.region,
    GREATEST(f.quantity_change, 0) AS inbound_quantity,
    GREATEST(-f.quantity_change, 0) AS outbound_quantity,
    CASE WHEN f.movement_type = 'DAMAGE'
        THEN ABS(f.quantity_change) * f.unit_cost
        ELSE 0 END AS damage_value
FROM {{ ref('stg_fact_inventory_movements') }} f
JOIN {{ ref('stg_dim_date') }} d USING (date_key)
JOIN {{ ref('stg_dim_product') }} p USING (product_key)
JOIN {{ ref('stg_dim_warehouse') }} w USING (warehouse_key)
""",

    "int_shipments_enriched": """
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
""",

    "int_finance_enriched": """
SELECT f.*, d.full_date, d.year_month,
    a.account_code, a.transaction_type,
    a.department, a.account_type,
    w.warehouse_id, w.city AS warehouse_city,
    CASE WHEN a.account_type = 'INCOME'
        THEN f.amount ELSE 0 END AS income_amount,
    CASE WHEN a.account_type = 'EXPENSE'
        THEN f.amount ELSE 0 END AS expense_amount
FROM {{ ref('stg_fact_finance') }} f
JOIN {{ ref('stg_dim_date') }} d USING (date_key)
JOIN {{ ref('stg_dim_finance_account') }} a
    USING (finance_account_key)
JOIN {{ ref('stg_dim_warehouse') }} w USING (warehouse_key)
""",

    "int_procurement_enriched": """
SELECT f.*, d.full_date AS order_date, d.year_month,
    p.stock_code, p.product_description,
    s.supplier_id, s.supplier_name, s.reliability_score,
    w.warehouse_id, w.city AS warehouse_city,
    CASE WHEN f.actual_date_key IS NOT NULL
        THEN 1 ELSE 0 END AS received_order_flag,
    CASE WHEN f.is_on_time IS TRUE
        THEN 1 ELSE 0 END AS on_time_order_flag,
    CASE WHEN f.order_status = 'CANCELLED'
        THEN 0 ELSE f.ordered_quantity
    END AS active_ordered_quantity
FROM {{ ref('stg_fact_procurement') }} f
JOIN {{ ref('stg_dim_date') }} d
    ON f.order_date_key = d.date_key
JOIN {{ ref('stg_dim_product') }} p
    ON f.product_key = p.product_key
JOIN {{ ref('stg_dim_supplier') }} s
    ON f.supplier_key = s.supplier_key
JOIN {{ ref('stg_dim_warehouse') }} w
    ON f.warehouse_key = w.warehouse_key
""",

    "int_inventory_balance": """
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
"""
}

keys = {
    "int_retail_enriched": "sales_key",
    "int_inventory_enriched": "inventory_key",
    "int_shipments_enriched": "shipment_key",
    "int_finance_enriched": "finance_key",
    "int_procurement_enriched": "procurement_key"
}

schema = []

for name, sql in models.items():
    (OUT / f"{name}.sql").write_text(
        "{{ config(materialized='view') }}\n\n"
        + sql.strip() + "\n",
        encoding="utf-8"
    )

    columns = (
        [{"name": keys[name], "data_tests": ["not_null", "unique"]}]
        if name in keys else [
            {"name": "warehouse_key", "data_tests": ["not_null"]},
            {"name": "product_key", "data_tests": ["not_null"]}
        ]
    )

    origin = "real" if name == "int_retail_enriched" else "synthetic"

    columns.append({
        "name": "data_origin",
        "data_tests": [
            "not_null",
            {"accepted_values": {"arguments": {"values": [origin]}}}
        ]
    })

    schema.append({
        "name": name,
        "description": name.replace("_", " ").title(),
        "columns": columns
    })

    print(f"Created: {name}")

(OUT / "intermediate.yml").write_text(
    yaml.safe_dump(
        {"version": 2, "models": schema},
        sort_keys=False
    ),
    encoding="utf-8"
)

tests = {
    "assert_inventory_balance_nonnegative":
        "SELECT * FROM {{ ref('int_inventory_balance') }} WHERE closing_quantity < 0",

    "assert_inventory_balance_unique_grain":
        "SELECT warehouse_key, product_key FROM {{ ref('int_inventory_balance') }} GROUP BY warehouse_key, product_key HAVING COUNT(*) > 1",

    "assert_inventory_balance_reconciliation":
        "SELECT SUM(closing_quantity) FROM {{ ref('int_inventory_balance') }} HAVING SUM(closing_quantity) IS DISTINCT FROM 278058",

    "assert_shipment_cost_reconciliation":
        "SELECT SUM(shipping_cost_gbp) FROM {{ ref('int_shipments_enriched') }} HAVING SUM(shipping_cost_gbp) IS DISTINCT FROM 4288329.26",

    "assert_retail_value_reconciliation":
        "SELECT SUM(line_amount) FROM {{ ref('int_retail_enriched') }} HAVING SUM(line_amount) IS DISTINCT FROM 19287250.568",

    "assert_procurement_quantity_integrity":
        "SELECT * FROM {{ ref('int_procurement_enriched') }} WHERE received_quantity IS DISTINCT FROM accepted_quantity + rejected_quantity",

    "assert_finance_signed_amount":
        "SELECT * FROM {{ ref('int_finance_enriched') }} WHERE signed_amount IS DISTINCT FROM income_amount - expense_amount"
}

for name, sql in tests.items():
    (DBT / "tests" / f"{name}.sql").write_text(
        sql + "\n", encoding="utf-8"
    )

print("-" * 60)
print("Intermediate models: 6")
print("Generic tests: 24")
print("Custom business tests: 7")
print("Generation completed successfully.")
