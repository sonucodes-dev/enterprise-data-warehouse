from pathlib import Path
from statistics import median
import json

import pandas as pd
from sqlalchemy import text

from src.utils.database import get_engine

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / "docs/benchmarks"
PLANS = OUT / "execution_plans"
SQL_DIR = ROOT / "warehouse/optimization"

OUT.mkdir(parents=True, exist_ok=True)
PLANS.mkdir(parents=True, exist_ok=True)
SQL_DIR.mkdir(parents=True, exist_ok=True)

REPETITIONS = 5

benchmarks = {

"monthly_sales": {

"gold": """
SELECT
    d.year_month,
    SUM(f.line_amount) AS gross_sales
FROM gold.fact_retail_sales f
JOIN gold.dim_date d USING (date_key)
WHERE f.transaction_type = 'SALE'
GROUP BY d.year_month
ORDER BY d.year_month
""",

"mart": """
SELECT year_month, gross_sales
FROM marts.mart_sales_monthly
ORDER BY year_month
"""
},

"product_sales": {

"gold": """
SELECT
    product_key,
    SUM(line_amount) AS gross_sales
FROM gold.fact_retail_sales
WHERE transaction_type = 'SALE'
GROUP BY product_key
ORDER BY product_key
""",

"mart": """
SELECT product_key, gross_sales
FROM marts.mart_sales_product
ORDER BY product_key
"""
},

"country_sales": {

"gold": """
SELECT
    country_key,
    SUM(line_amount) AS gross_sales
FROM gold.fact_retail_sales
WHERE transaction_type = 'SALE'
GROUP BY country_key
ORDER BY country_key
""",

"mart": """
SELECT country_key, gross_sales
FROM marts.mart_sales_country
ORDER BY country_key
"""
},

"carrier_performance": {

"gold": """
SELECT
    carrier_key,
    COUNT(*) AS shipments,
    COUNT(*) FILTER (
        WHERE is_on_time
    ) AS on_time_shipments,
    SUM(shipping_cost_gbp) AS shipping_cost
FROM gold.fact_shipments
GROUP BY carrier_key
ORDER BY carrier_key
""",

"mart": """
SELECT
    carrier_key,
    shipments,
    on_time_shipments,
    shipping_cost
FROM marts.mart_logistics_carrier
ORDER BY carrier_key
"""
},

"finance_monthly": {

"gold": """
SELECT
    d.year_month,
    SUM(f.signed_amount) AS net_ledger_amount
FROM gold.fact_finance f
JOIN gold.dim_date d USING (date_key)
GROUP BY d.year_month
ORDER BY d.year_month
""",

"mart": """
SELECT year_month, net_ledger_amount
FROM marts.mart_finance_monthly
ORDER BY year_month
"""
},

"supplier_procurement": {

"gold": """
SELECT
    supplier_key,
    COUNT(*) AS purchase_orders,
    SUM(ordered_value) AS ordered_value,
    SUM(outstanding_value) AS outstanding_value
FROM gold.fact_procurement
GROUP BY supplier_key
ORDER BY supplier_key
""",

"mart": """
SELECT
    supplier_key,
    purchase_orders,
    ordered_value,
    outstanding_value
FROM marts.mart_procurement_supplier
ORDER BY supplier_key
"""
}
}

engine = get_engine()

details = []
summary = []

def execute_plan(connection, query):

    result = connection.execute(
        text(
            "EXPLAIN (ANALYZE, BUFFERS, "
            "TIMING OFF, FORMAT JSON) "
            + query.strip()
        )
    ).scalar_one()

    if isinstance(result, str):
        result = json.loads(result)

    return result[0]


print("NEXUSDW PERFORMANCE BENCHMARKS")
print("=" * 90)
print(f"Repetitions per query variant: {REPETITIONS}")
print("Method: warm-cache EXPLAIN ANALYZE")
print()

try:

    with engine.connect() as connection:

        connection.execute(
            text("SET statement_timeout = '120s'")
        )

        connection.execute(
            text("SET jit = off")
        )

        server_version = connection.execute(
            text("SHOW server_version")
        ).scalar_one()

        print(f"PostgreSQL version: {server_version}")

        for name, variants in benchmarks.items():

            gold_sql = variants["gold"].strip()
            mart_sql = variants["mart"].strip()

            # Verify equivalent results before benchmarking.

            gold_rows = [
                tuple(row)
                for row in connection.execute(text(gold_sql))
            ]

            mart_rows = [
                tuple(row)
                for row in connection.execute(text(mart_sql))
            ]

            if gold_rows != mart_rows:
                raise ValueError(
                    f"Result mismatch: {name}"
                )

            measurements = {
                "gold": [],
                "mart": []
            }

            for variant, sql in variants.items():

                (SQL_DIR / f"{name}_{variant}.sql").write_text(
                    sql.strip() + ";\n",
                    encoding="utf-8"
                )

                # Warm-up execution, excluded from measurements.

                execute_plan(connection, sql)

            # Alternate execution order to reduce ordering bias.

            for trial in range(1, REPETITIONS + 1):

                order = (
                    ["gold", "mart"]
                    if trial % 2 else ["mart", "gold"]
                )

                for variant in order:

                    plan = execute_plan(
                        connection,
                        variants[variant]
                    )

                    root_plan = plan["Plan"]

                    elapsed = float(plan["Execution Time"])

                    measurements[variant].append(elapsed)

                    details.append({
                        "benchmark": name,
                        "variant": variant,
                        "trial": trial,
                        "execution_ms": elapsed,
                        "planning_ms": plan.get(
                            "Planning Time", 0
                        ),
                        "shared_hit_blocks": root_plan.get(
                            "Shared Hit Blocks", 0
                        ),
                        "shared_read_blocks": root_plan.get(
                            "Shared Read Blocks", 0
                        ),
                        "temp_read_blocks": root_plan.get(
                            "Temp Read Blocks", 0
                        ),
                        "temp_written_blocks": root_plan.get(
                            "Temp Written Blocks", 0
                        ),
                        "actual_rows": root_plan.get(
                            "Actual Rows", 0
                        ),
                        "result_verified": True
                    })

                    if trial == REPETITIONS:

                        (PLANS / f"{name}_{variant}.json").write_text(
                            json.dumps(
                                plan,
                                indent=2,
                                default=str
                            ),
                            encoding="utf-8"
                        )

            gold_median = median(measurements["gold"])
            mart_median = median(measurements["mart"])

            speedup = (
                gold_median / mart_median
                if mart_median > 0 else None
            )

            reduction = (
                100 * (gold_median - mart_median)
                / gold_median
                if gold_median > 0 else None
            )

            summary.append({
                "benchmark": name,
                "result_rows": len(gold_rows),
                "gold_median_ms": gold_median,
                "mart_median_ms": mart_median,
                "gold_min_ms": min(measurements["gold"]),
                "gold_max_ms": max(measurements["gold"]),
                "mart_min_ms": min(measurements["mart"]),
                "mart_max_ms": max(measurements["mart"]),
                "speedup_factor": speedup,
                "time_reduction_pct": reduction,
                "result_verified": True
            })

            print(
                f"{name:<25} "
                f"Gold: {gold_median:>10,.3f} ms | "
                f"Mart: {mart_median:>8,.3f} ms | "
                f"{speedup:>10,.2f}x"
                if speedup is not None else
                f"{name}: timing below measurement resolution"
            )

        metadata = {
            "postgresql_version": server_version,
            "repetitions": REPETITIONS,
            "warmup_runs_per_variant": 1,
            "cache_condition": "warm",
            "jit_enabled": False,
            "timing_method": "EXPLAIN ANALYZE",
            "comparison": "Gold aggregation versus precomputed mart",
            "results_verified": True,
            "includes_network_transfer": False,
            "includes_mart_refresh_cost": False
        }

        (OUT / "benchmark_metadata.json").write_text(
            json.dumps(metadata, indent=2),
            encoding="utf-8"
        )

    pd.DataFrame(details).to_csv(
        OUT / "benchmark_trials.csv",
        index=False
    )

    pd.DataFrame(summary).to_csv(
        OUT / "benchmark_summary.csv",
        index=False
    )

    print("=" * 90)
    print(f"Benchmark scenarios: {len(summary)}")
    print(f"Measured executions: {len(details)}")
    print(f"Execution plans saved: {len(benchmarks) * 2}")
    print(f"Reusable SQL files: {len(benchmarks) * 2}")
    print("Result equivalence: ALL PASSED")
    print("Performance benchmarking completed.")

finally:
    engine.dispose()
