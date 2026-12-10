from pathlib import Path
from datetime import datetime
from collections import Counter
import json
import shutil
import copy

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"
DESIGN = BASE / "design_system"
PROJECT = BASE / "NexusDW"
REPORT = PROJECT / "NexusDW.Report"
PAGES = REPORT / "definition/pages"

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def write_json(path, data):
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

tokens = read_json(DESIGN / "design_tokens.json")
C = tokens["colors"]

backup = (
    ROOT / "data/processed/powerbi_backups"
    / ("before_analytics_v2_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
)

shutil.copytree(REPORT, backup)

def literal(value):
    return {"expr": {"Literal": {"Value": value}}}

def string(value):
    return literal("'" + value.replace("'", "''") + "'")

def number(value):
    return literal(f"{value}D")

def boolean(value):
    return literal("true" if value else "false")

def color(value):
    return {"solid": {"color": string(value)}}

def set_properties(objects, name, properties):

    entries = objects.setdefault(name, [])

    if not entries:
        entries.append({"properties": {}})

    for entry in entries:
        entry.setdefault("properties", {}).update(properties)

def extract_fields(visual):

    result = []

    query = visual.get("query", {})

    for role, config in query.get(
        "queryState", {}
    ).items():

        for projection in config.get("projections", []):

            field = projection.get("field", {})

            for kind in ["Column", "Measure"]:

                if kind not in field:
                    continue

                result.append({
                    "role": role,
                    "kind": kind,
                    "name": field[kind]["Property"],
                    "field": copy.deepcopy(field),
                    "query_ref": projection.get("queryRef")
                })

    return result

def get_title(visual):

    entries = visual.get(
        "visualContainerObjects", {}
    ).get("title", [])

    for entry in entries:

        value = (
            entry.get("properties", {})
            .get("text", {})
            .get("expr", {})
            .get("Literal", {})
            .get("Value", "")
        )

        if value:
            return value.strip("'")

    return ""

def set_title(visual, title):

    container = visual.setdefault(
        "visualContainerObjects", {}
    )

    set_properties(
        container,
        "title",
        {
            "show": boolean(True),
            "text": string(title),
            "fontColor": color(C["text_primary"]),
            "fontSize": number(15),
            "fontFamily": string("Segoe UI Semibold")
        }
    )

def set_sort(visual, field, direction):

    visual["query"]["sortDefinition"] = {
        "sort": [{
            "field": copy.deepcopy(field["field"]),
            "direction": direction
        }],
        "isDefaultSort": False
    }

friendly_columns = {
    "year_month": "Month",
    "year_number": "Year",
    "full_date": "Date",
    "country_name": "Country",
    "destination_country": "Destination country",
    "warehouse_id": "Warehouse",
    "warehouse_city": "Warehouse city",
    "city": "City",
    "carrier_name": "Carrier",
    "carrier_id": "Carrier",
    "supplier_name": "Supplier",
    "supplier_id": "Supplier",
    "movement_type": "Movement type",
    "sla_status": "Delivery status",
    "transport_mode": "Transport mode",
    "service_type": "Service type",
    "department": "Department",
    "transaction_type": "Transaction type",
    "account_type": "Account category",
    "order_status": "Order status",
    "scenario": "Benchmark scenario",
    "metric": "Metric",
    "metric_name": "Metric"
}

friendly_measures = {
    "Gross Sales": "Gross merchandise sales",
    "Net Merchandise Sales": "Net merchandise sales",
    "Net Transaction Value": "Net transaction value",
    "Merchandise Cancellations": "Merchandise cancellations",
    "Sales Orders": "Sales orders",
    "Known Customers": "Known customers",
    "Average Order Value": "Average order value",
    "Closing Units Full Period": "Full-period closing stock",
    "Inventory Net Movement": "Net inventory movement",
    "Inventory Movements": "Inventory movements",
    "Inventory Damage Value": "Inventory damage value",
    "Capacity Utilization": "Capacity utilization",
    "Completed Shipments": "Completed shipments",
    "On Time Shipments": "On-time shipments",
    "Late Shipments": "Late shipments",
    "On Time Delivery Rate": "On-time delivery rate",
    "Total Shipping Cost": "Shipping cost",
    "Average Delivery Hours": "Average delivery hours",
    "Simulated Expenses": "Simulated expenses",
    "Simulated Other Income": "Simulated other income",
    "Net Ledger Amount": "Net ledger amount",
    "Financial Transactions": "Financial transactions",
    "Purchase Orders": "Purchase orders",
    "Ordered Value": "Ordered value",
    "Accepted Value": "Accepted value",
    "Outstanding Value": "Outstanding value",
    "Fulfillment Rate": "Fulfillment rate",
    "Supplier Rejection Rate": "Supplier rejection rate",
    "Gold Median Time": "Gold median time",
    "Mart Median Time": "Mart median time",
    "Observed Speedup": "Observed query speedup"
}

time_columns = {
    "year_month",
    "year_number",
    "full_date",
    "delivery_date",
    "order_date",
    "month_number"
}

chart_types = {
    "lineChart",
    "clusteredBarChart",
    "clusteredColumnChart",
    "donutChart",
    "pieChart",
    "areaChart",
    "barChart",
    "columnChart"
}

counts = Counter()
details = []
pending_writes = []

print("NEXUSDW PREMIUM ANALYTICAL REFINEMENT")
print("=" * 80)
print(f"Backup: {backup}")

for page_path in sorted(PAGES.glob("*/page.json")):

    page = read_json(page_path)
    page_name = page["displayName"]

    for path in sorted(
        (page_path.parent / "visuals").glob("*/visual.json")
    ):

        definition = read_json(path)

        counts["total_visuals"] += 1

        visual = definition["visual"]
        kind = visual["visualType"]

        if kind not in chart_types:
            continue

        original_bindings = copy.deepcopy(
            visual["query"]["queryState"]
        )

        fields = extract_fields(visual)

        measures = [
            field for field in fields
            if field["kind"] == "Measure"
        ]

        columns = [
            field for field in fields
            if field["kind"] == "Column"
        ]

        if not measures:
            raise ValueError(
                f"Chart without measure: {path}"
            )

        category = columns[0] if columns else None
        primary = measures[0]

        primary_label = friendly_measures.get(
            primary["name"], primary["name"]
        )

        old_title = get_title(visual)
        title = old_title
        sort_policy = "Preserved"

        # Monthly trends must follow time order.

        if category and category["name"] in time_columns:

            set_sort(
                visual,
                category,
                "Ascending"
            )

            sort_policy = "Chronological"

            counts["chronological_charts"] += 1

            if len(measures) == 1:

                title = f"{primary_label} trend"

            elif (
                "Gross Sales" in [
                    m["name"] for m in measures
                ]
                and "Net Merchandise Sales" in [
                    m["name"] for m in measures
                ]
            ):

                title = "Gross vs net merchandise sales"

            elif (
                "Ordered Value" in [
                    m["name"] for m in measures
                ]
                and "Accepted Value" in [
                    m["name"] for m in measures
                ]
            ):

                title = "Ordered vs accepted value"

        # Category comparisons: rank by actual measure.

        elif category and kind in {
            "clusteredBarChart",
            "clusteredColumnChart",
            "barChart",
            "columnChart"
        }:

            set_sort(
                visual,
                primary,
                "Descending"
            )

            sort_policy = "Descending by measure"

            counts["ranked_charts"] += 1

            category_label = friendly_columns.get(
                category["name"],
                category["name"].replace("_", " ")
            )

            if len(measures) == 1:

                title = (
                    f"{primary_label} by "
                    f"{category_label.lower()}"
                )

        # Distribution charts retain semantic colors.

        elif kind in {"donutChart", "pieChart"}:

            if category:

                category_label = friendly_columns.get(
                    category["name"],
                    category["name"].replace("_", " ")
                )

                title = (
                    f"{primary_label} by "
                    f"{category_label.lower()}"
                )

            counts["distribution_charts"] += 1

        if not title:
            title = primary_label

        set_title(visual, title)

        objects = visual.setdefault("objects", {})

        # Apply readable analytical labels.

        set_properties(
            objects,
            "labels",
            {
                "color": color(C["text_secondary"]),
                "fontSize": number(11)
            }
        )

        if kind in {"donutChart", "pieChart"}:

            set_properties(
                objects,
                "legend",
                {
                    "show": boolean(True),
                    "labelColor": color(C["text_secondary"]),
                    "fontSize": number(11)
                }
            )

        elif kind in {
            "lineChart",
            "areaChart"
        }:

            set_properties(
                objects,
                "labels",
                {"show": boolean(False)}
            )

        # Preserve the complete original field bindings.

        assert (
            visual["query"]["queryState"]
            == original_bindings
        )

        counts["charts_refined"] += 1

        if title != old_title:
            counts["titles_improved"] += 1

        details.append({
            "page": page_name,
            "visual_id": definition["name"],
            "visual_type": kind,
            "previous_title": old_title,
            "new_title": title,
            "sort_policy": sort_policy,
            "primary_measure": primary["name"],
            "category": (
                category["name"] if category else None
            ),
            "bindings_preserved": True
        })

        pending_writes.append((path, definition))

        print(
            f"{page_name:<31} | "
            f"{sort_policy:<23} | "
            f"{title}"
        )

assert counts["total_visuals"] == 122
assert counts["charts_refined"] == 27

# Save only after all chart definitions pass checks.

for path, definition in pending_writes:
    write_json(path, definition)

summary = {
    "design_version": "2.0.0",
    "charts_refined": counts["charts_refined"],
    "chronological_charts": counts["chronological_charts"],
    "ranked_charts": counts["ranked_charts"],
    "distribution_charts": counts["distribution_charts"],
    "titles_improved": counts["titles_improved"],
    "total_visuals": counts["total_visuals"],
    "original_bindings_preserved": True,
    "top_n_filters_added": False,
    "new_dax_measures_added": False,
    "desktop_rendering_verified": False,
    "backup": str(backup),
    "details": details
}

write_json(
    DESIGN / "premium_analytics_summary.json",
    summary
)

print("=" * 80)
print(f"Charts refined: {counts['charts_refined']}")
print(f"Chronological charts: {counts['chronological_charts']}")
print(f"Ranked charts: {counts['ranked_charts']}")
print(f"Distribution charts: {counts['distribution_charts']}")
print(f"Chart titles improved: {counts['titles_improved']}")
print(f"Total visuals preserved: {counts['total_visuals']}")
print("Original query bindings: PRESERVED")
print("Original DAX calculations: PRESERVED")
print("Premium analytical refinement completed.")
print("Desktop rendering validation pending.")
