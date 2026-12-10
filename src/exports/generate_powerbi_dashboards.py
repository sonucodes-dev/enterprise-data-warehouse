from pathlib import Path
import json
import hashlib
from itertools import combinations

from src.exports.generate_powerbi_visuals import (
    VisualBuilder,
    build_model_index,
    validate_fields,
    write_json
)

ROOT = Path(__file__).resolve().parents[2]
REPORTS = ROOT / "reports/powerbi"
PROJECT = REPORTS / "NexusDW"
MODEL = PROJECT / "NexusDW.SemanticModel/definition"
PAGES = PROJECT / "NexusDW.Report/definition/pages"

S = "fact_retail_sales"
I = "fact_inventory_movements"
L = "fact_shipments"
F = "fact_finance"
P = "fact_procurement"

generated = []

def create_page(name, cards, charts, slicers=None):

    builder = VisualBuilder(name)
    slicers = slicers or []
    visuals = []

    card_width = (1560 - (len(cards) - 1) * 10) // len(cards)

    for index, (title, table, measure) in enumerate(cards):

        visuals.append(builder.card(
            title, table, measure,
            20 + index * (card_width + 10),
            20, card_width, 140
        ))

    chart_top = 260 if slicers else 180

    for index, (title, table, column) in enumerate(slicers):

        slicer_width = (1560 - (len(slicers) - 1) * 20) // len(slicers)

        visuals.append(builder.slicer(
            title, table, column,
            20 + index * (slicer_width + 20),
            180, slicer_width, 60
        ))

    chart_height = (880 - chart_top - 20) // 2

    for index, chart in enumerate(charts):

        title, kind, category_table, category, measure_table, measures = chart

        x = 20 + (index % 2) * 790
        y = chart_top + (index // 2) * (chart_height + 20)

        visuals.append(builder.chart(
            title, kind,
            category_table, category,
            measure_table, measures,
            x, y, 770, chart_height
        ))

    generated.append({
        "page": name,
        "visuals": len(visuals),
        "cards": len(cards),
        "charts": len(charts),
        "slicers": len(slicers)
    })

    print(f"{name:<35} {len(visuals):>3} visuals")


print("NEXUSDW AUTOMATED DASHBOARD GENERATION")
print("=" * 80)

# SALES INTELLIGENCE

create_page(
    "Sales Intelligence",
    [
        ("Gross Merchandise Sales", S, "Gross Sales"),
        ("Net Merchandise Sales", S, "Net Merchandise Sales"),
        ("Sales Orders", S, "Sales Orders"),
        ("Known Customers", S, "Known Customers"),
        ("Average Order Value", S, "Average Order Value"),
        ("Units Sold", S, "Units Sold")
    ],
    [
        (
            "Monthly Gross and Net Sales",
            "lineChart",
            "dim_date", "year_month",
            S, ["Gross Sales", "Net Merchandise Sales"]
        ),
        (
            "Sales by Country",
            "clusteredBarChart",
            "dim_country", "country_name",
            S, ["Gross Sales"]
        ),
        (
            "Monthly Order Volume",
            "clusteredColumnChart",
            "dim_date", "year_month",
            S, ["Sales Orders"]
        ),
        (
            "Monthly Cancellation Value",
            "lineChart",
            "dim_date", "year_month",
            S, ["Merchandise Cancellations"]
        )
    ],
    [
        ("Reporting Period", "dim_date", "year_month"),
        ("Country", "dim_country", "country_name")
    ]
)

# INVENTORY INTELLIGENCE

create_page(
    "Inventory Intelligence",
    [
        ("Full Period Closing Units", I, "Closing Units Full Period"),
        ("Capacity Utilization", I, "Capacity Utilization"),
        ("Inventory Movements", I, "Inventory Movements"),
        ("Damage Value", I, "Inventory Damage Value")
    ],
    [
        (
            "Closing Stock by Warehouse",
            "clusteredBarChart",
            "dim_warehouse", "warehouse_id",
            I, ["Closing Units Full Period"]
        ),
        (
            "Monthly Net Stock Movement",
            "lineChart",
            "dim_date", "year_month",
            I, ["Inventory Net Movement"]
        ),
        (
            "Inventory Movement Types",
            "donutChart",
            I, "movement_type",
            I, ["Inventory Movements"]
        ),
        (
            "Damage Value by Warehouse",
            "clusteredColumnChart",
            "dim_warehouse", "city",
            I, ["Inventory Damage Value"]
        )
    ],
    [
        ("Warehouse", "dim_warehouse", "warehouse_id")
    ]
)

# LOGISTICS INTELLIGENCE

create_page(
    "Logistics Intelligence",
    [
        ("Completed Shipments", L, "Completed Shipments"),
        ("On-Time Shipments", L, "On Time Shipments"),
        ("Late Shipments", L, "Late Shipments"),
        ("On-Time Delivery Rate", L, "On Time Delivery Rate"),
        ("Shipping Cost", L, "Total Shipping Cost"),
        ("Average Delivery Hours", L, "Average Delivery Hours")
    ],
    [
        (
            "Monthly Shipment Volume",
            "lineChart",
            "dim_date", "year_month",
            L, ["Completed Shipments"]
        ),
        (
            "On-Time vs Late Deliveries",
            "donutChart",
            L, "sla_status",
            L, ["Completed Shipments"]
        ),
        (
            "Carrier SLA Performance",
            "clusteredBarChart",
            "dim_carrier", "carrier_name",
            L, ["On Time Delivery Rate"]
        ),
        (
            "Shipping Cost by Transport Mode",
            "clusteredColumnChart",
            "dim_carrier", "transport_mode",
            L, ["Total Shipping Cost"]
        )
    ],
    [
        ("Delivery Period", "dim_date", "year_month"),
        ("Carrier", "dim_carrier", "carrier_name")
    ]
)

# FINANCIAL INTELLIGENCE

create_page(
    "Financial Intelligence",
    [
        ("Simulated Expenses", F, "Simulated Expenses"),
        ("Simulated Other Income", F, "Simulated Other Income"),
        ("Net Ledger Amount", F, "Net Ledger Amount"),
        ("Financial Transactions", F, "Financial Transactions")
    ],
    [
        (
            "Monthly Simulated Expenses",
            "lineChart",
            "dim_date", "year_month",
            F, ["Simulated Expenses"]
        ),
        (
            "Expense Distribution by Department",
            "donutChart",
            "dim_finance_account", "department",
            F, ["Simulated Expenses"]
        ),
        (
            "Expenses by Transaction Type",
            "clusteredBarChart",
            "dim_finance_account", "transaction_type",
            F, ["Simulated Expenses"]
        ),
        (
            "Monthly Simulated Other Income",
            "clusteredColumnChart",
            "dim_date", "year_month",
            F, ["Simulated Other Income"]
        )
    ],
    [
        ("Transaction Period", "dim_date", "year_month"),
        ("Department", "dim_finance_account", "department")
    ]
)

# PROCUREMENT INTELLIGENCE

create_page(
    "Procurement Intelligence",
    [
        ("Purchase Orders", P, "Purchase Orders"),
        ("Ordered Value", P, "Ordered Value"),
        ("Accepted Value", P, "Accepted Value"),
        ("Outstanding Value", P, "Outstanding Value"),
        ("Fulfillment Rate", P, "Fulfillment Rate"),
        ("Supplier Rejection Rate", P, "Supplier Rejection Rate")
    ],
    [
        (
            "Monthly Purchase Order Value",
            "lineChart",
            "dim_date", "year_month",
            P, ["Ordered Value", "Accepted Value"]
        ),
        (
            "Purchase Order Status",
            "donutChart",
            P, "order_status",
            P, ["Purchase Orders"]
        ),
        (
            "Monthly Procurement Fulfillment",
            "lineChart",
            "dim_date", "year_month",
            P, ["Fulfillment Rate"]
        ),
        (
            "Outstanding Value by Warehouse",
            "clusteredBarChart",
            "dim_warehouse", "warehouse_id",
            P, ["Outstanding Value"]
        )
    ],
    [
        ("Order Period", "dim_date", "year_month"),
        ("Supplier", "dim_supplier", "supplier_name")
    ]
)

# ENGINEERING QUALITY DATASET

import csv

DATA = REPORTS / "semantic_model/data"

quality = json.loads(
    (ROOT / "reports/data_quality/export_validation.json")
    .read_text(encoding="utf-8")
)

dbt_results = json.loads(
    (ROOT / "dbt/target/run_results.json")
    .read_text(encoding="utf-8")
)

dbt_tests = [
    result for result in dbt_results["results"]
    if result["unique_id"].startswith("test.")
]

dbt_passed = sum(
    result["status"] == "pass"
    for result in dbt_tests
)

with (ROOT / "docs/benchmarks/benchmark_summary.csv").open(
    encoding="utf-8", newline=""
) as file:
    benchmarks = list(csv.DictReader(file))

quality_rows = [
    ("dbt_tests_passed", dbt_passed, "dbt"),
    ("dbt_tests_total", len(dbt_tests), "dbt"),
    ("export_files_validated", quality["files_validated"], "Exports"),
    ("export_datasets_validated", quality["datasets_validated"], "Exports"),
    ("export_rows_validated", quality["analytical_rows_validated"], "Exports"),
    ("cross_format_comparisons", quality["cross_format_cell_comparisons"], "Exports"),
    ("executive_kpis_validated", quality["executive_kpis_validated"], "Regression"),
    ("benchmark_scenarios", len(benchmarks), "Benchmarks")
]

quality_path = DATA / "engineering_quality.csv"

with quality_path.open(
    "w", encoding="utf-8", newline=""
) as file:
    writer = csv.writer(file)
    writer.writerow(["metric_name", "metric_value", "category"])
    writer.writerows(quality_rows)

benchmark_path = DATA / "engineering_benchmarks.csv"

with benchmark_path.open(
    "w", encoding="utf-8", newline=""
) as file:
    writer = csv.writer(file)
    writer.writerow([
        "benchmark", "gold_median_ms",
        "mart_median_ms", "speedup_factor"
    ])

    for row in benchmarks:
        writer.writerow([
            row["benchmark"],
            row["gold_median_ms"],
            row["mart_median_ms"],
            row["speedup_factor"]
        ])

def engineering_table(name, columns, measures):

    lines = [f"table {name}", ""]

    for column, tmdl_type, m_type in columns:

        lines.extend([
            f"\tcolumn {column}",
            f"\t\tdataType: {tmdl_type}",
            f"\t\tsourceColumn: {column}",
            "\t\tsummarizeBy: none",
            ""
        ])

    for measure, formula, fmt in measures:

        lines.extend([
            f"\tmeasure '{measure}' = {formula}",
            f"\t\tformatString: {fmt}",
            ""
        ])

    transforms = ", ".join(
        '{"' + column + '", ' + m_type + '}'
        for column, tmdl_type, m_type in columns
    )

    csv_path = (DATA / f"{name}.csv").as_posix()

    lines.extend([
        f"\tpartition {name} = m",
        "\t\tmode: import",
        "\t\tsource =",
        "\t\t\tlet",
        f'\t\t\t    Source = Csv.Document(File.Contents("{csv_path}"), [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
        "\t\t\t    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
        f'\t\t\t    Typed = Table.TransformColumnTypes(Headers, {{{transforms}}}, "en-GB")',
        "\t\t\tin",
        "\t\t\t    Typed",
        ""
    ])

    (MODEL / "tables" / f"{name}.tmdl").write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

    model_path = MODEL / "model.tmdl"
    content = model_path.read_text(encoding="utf-8")

    reference = f"ref table {name}"

    if reference not in content.splitlines():
        model_path.write_text(
            content.rstrip() + "\n" + reference + "\n",
            encoding="utf-8"
        )

Q = "engineering_quality"
B = "engineering_benchmarks"

quality_measures = []

for label, metric in [
    ("Passed dbt Tests", "dbt_tests_passed"),
    ("Verified Export Files", "export_files_validated"),
    ("Cross Format Comparisons", "cross_format_comparisons"),
    ("Benchmark Scenarios", "benchmark_scenarios")
]:

    quality_measures.append((
        label,
        f'CALCULATE(SUM({Q}[metric_value]), {Q}[metric_name] = "{metric}")',
        "#,##0"
    ))

engineering_table(
    Q,
    [
        ("metric_name", "string", "type text"),
        ("metric_value", "int64", "Int64.Type"),
        ("category", "string", "type text")
    ],
    quality_measures
)

engineering_table(
    B,
    [
        ("benchmark", "string", "type text"),
        ("gold_median_ms", "double", "type number"),
        ("mart_median_ms", "double", "type number"),
        ("speedup_factor", "double", "type number")
    ],
    [
        ("Gold Median Time", f"MAX({B}[gold_median_ms])", "0.000"),
        ("Mart Median Time", f"MAX({B}[mart_median_ms])", "0.000"),
        ("Observed Speedup", f"MAX({B}[speedup_factor])", '#,##0.00"x"')
    ]
)

builder = VisualBuilder("Data Quality and Engineering")

for index, (measure, formula, fmt) in enumerate(quality_measures):

    builder.card(
        measure, Q, measure,
        20 + index * 395, 20, 375, 140
    )

builder.chart(
    "Gold Query Median Execution Time (ms)",
    "clusteredBarChart",
    B, "benchmark",
    B, ["Gold Median Time"],
    20, 180, 770, 340
)

builder.chart(
    "Mart Query Median Execution Time (ms)",
    "clusteredBarChart",
    B, "benchmark",
    B, ["Mart Median Time"],
    810, 180, 770, 340
)

builder.chart(
    "Observed Query Speedup",
    "clusteredBarChart",
    B, "benchmark",
    B, ["Observed Speedup"],
    20, 540, 770, 340
)

builder.table(
    "Engineering Validation Metrics",
    [
        (Q, "metric_name", "Column"),
        (Q, "metric_value", "Column"),
        (Q, "category", "Column")
    ],
    810, 540, 770, 340
)

generated.append({
    "page": "Data Quality and Engineering",
    "visuals": 8,
    "cards": 4,
    "charts": 3,
    "tables": 1,
    "slicers": 0
})

print(f"{'Data Quality and Engineering':<35}   8 visuals")

# VALIDATE EVERY REPORT PAGE

index = build_model_index()

total_visuals = 0
total_bindings = 0
page_count = 0

print("-" * 80)
print("VALIDATING ALL REPORT PAGES")

for page_dir in sorted(PAGES.iterdir()):

    if not page_dir.is_dir():
        continue

    page_file = page_dir / "page.json"

    if not page_file.exists():
        continue

    page = json.loads(page_file.read_text(encoding="utf-8"))

    visuals = [
        json.loads(path.read_text(encoding="utf-8"))
        for path in sorted(
            (page_dir / "visuals").glob("*/visual.json")
        )
    ]

    for visual in visuals:

        total_bindings += validate_fields(visual, index)

        pos = visual["position"]

        if pos["x"] + pos["width"] > page["width"]:
            raise ValueError("Visual exceeds page width")

        if pos["y"] + pos["height"] > page["height"]:
            raise ValueError("Visual exceeds page height")

    for first, second in combinations(visuals, 2):

        a = first["position"]
        b = second["position"]

        overlap = (
            a["x"] < b["x"] + b["width"]
            and a["x"] + a["width"] > b["x"]
            and a["y"] < b["y"] + b["height"]
            and a["y"] + a["height"] > b["y"]
        )

        if overlap:
            raise ValueError(
                f"Overlapping visuals: {page['displayName']}"
            )

    page_count += 1
    total_visuals += len(visuals)

    print(
        f"{page['displayName']:<35} "
        f"{len(visuals):>3} visuals | PASSED"
    )

measure_count = sum(
    len(table["Measure"])
    for table in index.values()
)

summary = {
    "report_pages": page_count,
    "model_tables": len(index),
    "model_measures": measure_count,
    "visual_definitions": total_visuals,
    "field_bindings_validated": total_bindings,
    "overlap_validation": "PASSED",
    "field_binding_validation": "PASSED",
    "desktop_rendering_verified": False,
    "generated_pages": generated
}

write_json(
    REPORTS / "dashboard_generation_summary.json",
    summary
)

assert page_count == 7
assert total_visuals == 73
assert len(index) == 16
assert measure_count == 47

print("=" * 80)
print(f"Report pages: {page_count}")
print(f"Semantic model tables: {len(index)}")
print(f"DAX measures: {measure_count}")
print(f"Visual definitions: {total_visuals}")
print(f"Field bindings validated: {total_bindings}")
print("Canvas boundary validation: PASSED")
print("Visual overlap validation: PASSED")
print("All seven dashboard pages generated successfully.")
