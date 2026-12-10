from pathlib import Path
from time import perf_counter

import pandas as pd
from sqlalchemy import text

from src.utils.database import get_engine

ROOT = Path(__file__).resolve().parents[2]

SQL_DIR = ROOT / "analytics/sql"
REPORT_DIR = ROOT / "reports/advanced_analytics"

SQL_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

queries = {

"01_monthly_sales_growth": """
WITH monthly AS (
    SELECT year_month, gross_sales,
        net_merchandise_sales,
        LAG(gross_sales) OVER (
            ORDER BY year_month
        ) AS previous_month_sales
    FROM marts.mart_sales_monthly
)
SELECT *,
    ROUND(
        100.0 * (gross_sales - previous_month_sales)
        / NULLIF(previous_month_sales, 0), 2
    ) AS mom_growth_pct
FROM monthly
ORDER BY year_month
""",

"02_running_sales_total": """
SELECT
    year_month,
    gross_sales,
    SUM(gross_sales) OVER (
        ORDER BY year_month
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_sales,
    ROUND(
        AVG(gross_sales) OVER (
            ORDER BY year_month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2
    ) AS rolling_3_month_average
FROM marts.mart_sales_monthly
ORDER BY year_month
""",

"03_product_pareto_analysis": """
WITH ranked AS (
    SELECT
        stock_code,
        product_description,
        gross_sales,
        ROW_NUMBER() OVER (
            ORDER BY gross_sales DESC, stock_code
        ) AS product_rank,
        SUM(gross_sales) OVER () AS total_sales,
        SUM(gross_sales) OVER (
            ORDER BY gross_sales DESC, stock_code
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_sales
    FROM marts.mart_sales_product
)
SELECT *,
    ROUND(
        100.0 * gross_sales / NULLIF(total_sales, 0), 4
    ) AS sales_share_pct,
    ROUND(
        100.0 * cumulative_sales / NULLIF(total_sales, 0), 2
    ) AS cumulative_share_pct
FROM ranked
ORDER BY product_rank
""",

"04_customer_rfm_segmentation": """
WITH reference_date AS (
    SELECT MAX(full_date) + 1 AS as_of_date
    FROM marts.int_retail_enriched
),
rfm AS (
    SELECT
        customer_key,
        customer_id,
        (SELECT as_of_date FROM reference_date)
            - MAX(full_date) AS recency_days,
        COUNT(DISTINCT invoice_no) AS frequency,
        SUM(line_amount) AS monetary_value
    FROM marts.int_retail_enriched
    WHERE transaction_type = 'SALE'
        AND customer_key <> 0
    GROUP BY customer_key, customer_id
),
scores AS (
    SELECT *,
        NTILE(5) OVER (
            ORDER BY recency_days DESC, customer_key
        ) AS r_score,
        NTILE(5) OVER (
            ORDER BY frequency, customer_key
        ) AS f_score,
        NTILE(5) OVER (
            ORDER BY monetary_value, customer_key
        ) AS m_score
    FROM rfm
)
SELECT *,
    r_score + f_score + m_score AS rfm_score,
    CASE
        WHEN r_score >= 4
            AND f_score >= 4
            AND m_score >= 4
            THEN 'CHAMPIONS'
        WHEN f_score >= 4 AND r_score >= 3
            THEN 'LOYAL'
        WHEN r_score = 5 AND f_score <= 2
            THEN 'NEW_OR_RECENT'
        WHEN r_score <= 2 AND f_score >= 3
            THEN 'AT_RISK'
        WHEN r_score <= 2 AND f_score <= 2
            THEN 'HIBERNATING'
        ELSE 'REGULAR'
    END AS customer_segment
FROM scores
ORDER BY rfm_score DESC, customer_key
""",

"05_customer_cohort_retention": """
WITH activity AS (
    SELECT DISTINCT
        customer_key,
        DATE_TRUNC('month', full_date)::DATE AS activity_month
    FROM marts.int_retail_enriched
    WHERE transaction_type = 'SALE'
        AND customer_key <> 0
),
cohorts AS (
    SELECT
        customer_key,
        MIN(activity_month) AS cohort_month
    FROM activity
    GROUP BY customer_key
),
sizes AS (
    SELECT cohort_month, COUNT(*) AS cohort_size
    FROM cohorts
    GROUP BY cohort_month
),
retention AS (
    SELECT
        c.cohort_month,
        a.activity_month,
        (
            EXTRACT(YEAR FROM a.activity_month)
            - EXTRACT(YEAR FROM c.cohort_month)
        ) * 12
        + EXTRACT(MONTH FROM a.activity_month)
        - EXTRACT(MONTH FROM c.cohort_month)
            AS month_number,
        COUNT(*) AS active_customers
    FROM activity a
    JOIN cohorts c USING (customer_key)
    GROUP BY c.cohort_month, a.activity_month
)
SELECT
    r.*,
    s.cohort_size,
    ROUND(
        100.0 * r.active_customers
        / NULLIF(s.cohort_size, 0), 2
    ) AS retention_rate_pct
FROM retention r
JOIN sizes s USING (cohort_month)
ORDER BY cohort_month, month_number
""",

"06_country_sales_contribution": """
SELECT
    country_name,
    gross_sales,
    sales_orders,
    known_customers,
    average_order_value,
    DENSE_RANK() OVER (
        ORDER BY gross_sales DESC
    ) AS country_rank,
    ROUND(
        100.0 * gross_sales
        / NULLIF(SUM(gross_sales) OVER (), 0), 2
    ) AS global_sales_share_pct
FROM marts.mart_sales_country
ORDER BY country_rank
""",

"07_inventory_abc_analysis": """
WITH product_movement AS (
    SELECT
        product_key,
        stock_code,
        SUM(ABS(quantity_change) * unit_cost)
            AS movement_activity_value
    FROM marts.int_inventory_enriched
    GROUP BY product_key, stock_code
),
ranked AS (
    SELECT *,
        SUM(movement_activity_value) OVER ()
            AS total_activity_value,
        SUM(movement_activity_value) OVER (
            ORDER BY movement_activity_value DESC, product_key
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_activity_value
    FROM product_movement
)
SELECT *,
    ROUND(
        100.0 * cumulative_activity_value
        / NULLIF(total_activity_value, 0), 2
    ) AS cumulative_share_pct,
    CASE
        WHEN (cumulative_activity_value - movement_activity_value)
            / NULLIF(total_activity_value, 0) < 0.80
            THEN 'A'
        WHEN (cumulative_activity_value - movement_activity_value)
            / NULLIF(total_activity_value, 0) < 0.95
            THEN 'B'
        ELSE 'C'
    END AS abc_class
FROM ranked
ORDER BY movement_activity_value DESC
""",

"08_inventory_stock_alerts": """
SELECT
    warehouse_id,
    stock_code,
    product_description,
    opening_quantity,
    inbound_quantity,
    outbound_quantity,
    closing_quantity,
    CASE
        WHEN closing_quantity = 0
            THEN 'OUT_OF_STOCK'
        WHEN closing_quantity <= 5
            THEN 'LOW_STOCK'
        WHEN closing_quantity >= 100
            THEN 'HIGH_STOCK'
        ELSE 'NORMAL'
    END AS stock_status
FROM marts.mart_inventory_stock
ORDER BY closing_quantity, warehouse_id, stock_code
""",

"09_carrier_performance_ranking": """
SELECT *,
    DENSE_RANK() OVER (
        ORDER BY on_time_rate_pct DESC
    ) AS sla_rank,
    DENSE_RANK() OVER (
        ORDER BY average_shipment_cost
    ) AS cost_rank,
    DENSE_RANK() OVER (
        ORDER BY average_delivery_hours
    ) AS delivery_speed_rank
FROM marts.mart_logistics_carrier
ORDER BY sla_rank, carrier_key
""",

"10_supplier_performance_ranking": """
SELECT *,
    DENSE_RANK() OVER (
        ORDER BY on_time_rate_pct DESC NULLS LAST
    ) AS on_time_rank,
    DENSE_RANK() OVER (
        ORDER BY rejection_rate_pct ASC NULLS LAST
    ) AS quality_rank,
    DENSE_RANK() OVER (
        ORDER BY average_lead_time_days ASC NULLS LAST
    ) AS lead_time_rank
FROM marts.mart_procurement_supplier
ORDER BY on_time_rank, supplier_key
""",

"11_finance_expense_contribution": """
SELECT
    department,
    transaction_type,
    expense_amount,
    ROUND(
        100.0 * expense_amount
        / NULLIF(SUM(expense_amount) OVER (), 0), 2
    ) AS expense_share_pct,
    DENSE_RANK() OVER (
        ORDER BY expense_amount DESC
    ) AS expense_rank
FROM marts.mart_finance_department
WHERE account_type = 'EXPENSE'
ORDER BY expense_rank
""",

"12_shipment_delivery_percentiles": """
SELECT
    shipment_category,
    COUNT(*) AS completed_shipments,
    ROUND(AVG(delivery_duration_hours), 2)
        AS average_hours,
    ROUND(
        PERCENTILE_CONT(0.50) WITHIN GROUP (
            ORDER BY delivery_duration_hours
        )::NUMERIC, 2
    ) AS median_hours,
    ROUND(
        PERCENTILE_CONT(0.90) WITHIN GROUP (
            ORDER BY delivery_duration_hours
        )::NUMERIC, 2
    ) AS p90_hours,
    ROUND(
        PERCENTILE_CONT(0.95) WITHIN GROUP (
            ORDER BY delivery_duration_hours
        )::NUMERIC, 2
    ) AS p95_hours
FROM marts.int_shipments_enriched
GROUP BY shipment_category
ORDER BY shipment_category
"""
}

engine = get_engine()

results = []

print("NEXUSDW ADVANCED SQL ANALYTICS")
print("-" * 85)

try:
    with engine.connect() as connection:

        for name, query in queries.items():

            sql = query.strip()

            (SQL_DIR / f"{name}.sql").write_text(
                sql + ";\n",
                encoding="utf-8"
            )

            started = perf_counter()

            frame = pd.read_sql_query(
                text(sql),
                connection,
                coerce_float=False
            )

            elapsed = round(
                (perf_counter() - started) * 1000, 2
            )

            if frame.empty:
                raise ValueError(f"Empty analytical result: {name}")

            frame.to_csv(
                REPORT_DIR / f"{name}.csv",
                index=False
            )

            results.append({
                "query": name,
                "records": len(frame),
                "elapsed_ms": elapsed,
                "status": "PASSED"
            })

            print(
                f"{name:<36} "
                f"{len(frame):>8,} rows | "
                f"{elapsed:>10,.2f} ms | PASSED"
            )

    pd.DataFrame(results).to_csv(
        REPORT_DIR / "execution_summary.csv",
        index=False
    )

    print("-" * 85)
    print(f"Queries executed: {len(results)}")
    print(f"Queries passed: {len(results)}")
    print(f"SQL files generated: {len(queries)}")
    print(f"Reports generated: {len(results) + 1}")
    print("Advanced SQL analytics completed successfully.")

finally:
    engine.dispose()
