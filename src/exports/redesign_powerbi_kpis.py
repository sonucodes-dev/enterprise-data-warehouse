from pathlib import Path
from datetime import datetime
from collections import Counter
import hashlib
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"
DESIGN = BASE / "design_system"
PROJECT = BASE / "NexusDW"
REPORT = PROJECT / "NexusDW.Report"
DEFINITION = REPORT / "definition"
PAGES = DEFINITION / "pages"

def read_json(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

tokens = read_json(DESIGN / "design_tokens.json")

C = tokens["colors"]
measure_colors = tokens["measure_colors"]

theme = read_json(
    DESIGN / "NexusDW-Premium-V2.json"
)

backup = (
    ROOT / "data/processed/powerbi_backups"
    / ("before_kpi_v2_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
)

shutil.copytree(REPORT, backup)

print("NEXUSDW PREMIUM V2 KPI REDESIGN")
print("=" * 80)
print(f"Backup: {backup}")

def literal(value):
    return {
        "expr": {
            "Literal": {
                "Value": value
            }
        }
    }

def string(value):
    return literal(
        "'" + value.replace("'", "''") + "'"
    )

def color(value):
    return {
        "solid": {
            "color": string(value)
        }
    }

def number(value):
    return literal(f"{value}D")

def boolean(value):
    return literal(
        "true" if value else "false"
    )

def set_properties(objects, name, properties):

    entries = objects.setdefault(name, [])

    if not entries:
        entries.append({"properties": {}})

    for entry in entries:
        entry.setdefault(
            "properties", {}
        ).update(properties)

currency_measures = {
    "Gross Sales",
    "Net Merchandise Sales",
    "Net Transaction Value",
    "Merchandise Cancellations",
    "Previous Month Sales",
    "Inventory Damage Value",
    "Total Shipping Cost",
    "Simulated Expenses",
    "Simulated Other Income",
    "Net Ledger Amount",
    "Ordered Value",
    "Accepted Value",
    "Outstanding Value"
}

percentage_measures = {
    "Cancellation Value Rate",
    "Monthly Sales Growth",
    "Capacity Utilization",
    "On Time Delivery Rate",
    "Fulfillment Rate",
    "Supplier Rejection Rate"
}

decimal_measures = {
    "Average Order Value",
    "Average Shipping Cost",
    "Average Delivery Hours",
    "Average Expense",
    "Observed Speedup",
    "Gold Median Time",
    "Mart Median Time"
}

short_titles = {
    "Historical Gross Sales": "Gross sales | Historical",
    "Historical Sales Orders": "Sales orders | Historical",
    "Simulated Closing Units": "Closing stock | Simulated",
    "Simulated Shipments": "Shipments | Simulated",
    "Simulated On-Time Rate": "On-time rate | Simulated",
    "Simulated Purchase Orders": "Purchase orders | Simulated",
    "Gross Merchandise Sales": "Gross merchandise sales",
    "Net Merchandise Sales": "Net merchandise sales",
    "Full Period Closing Units": "Closing inventory",
    "Cross Format Comparisons": "Cross-format checks",
    "Passed dbt Tests": "Passed dbt tests",
    "Verified Export Files": "Verified export files"
}

# Register premium theme.

theme_name = "NexusDW-Premium-V2.json"

theme_path = (
    REPORT
    / "StaticResources/RegisteredResources"
    / theme_name
)

write_json(theme_path, theme)

report_path = DEFINITION / "report.json"
report = read_json(report_path)

collection = report.setdefault(
    "themeCollection", {}
)

custom_theme = collection.setdefault(
    "customTheme", {}
)

custom_theme["name"] = theme_name
custom_theme["type"] = "RegisteredResources"

if "reportVersionAtImport" not in custom_theme:
    custom_theme["reportVersionAtImport"] = "5.55"

packages = report.setdefault(
    "resourcePackages", []
)

registered = next(
    (
        package for package in packages
        if package.get("name") == "RegisteredResources"
    ),
    None
)

if registered is None:

    registered = {
        "name": "RegisteredResources",
        "type": "RegisteredResources",
        "items": []
    }

    packages.append(registered)

items = registered.setdefault("items", [])

old_theme = next(
    (
        item for item in items
        if item.get("name") == "NexusDW-Dark.json"
    ),
    None
)

new_item = (
    dict(old_theme)
    if old_theme else {"type": "Image"}
)

new_item["name"] = theme_name
new_item["path"] = theme_name

registered["items"] = [
    item for item in items
    if item.get("name") != theme_name
] + [new_item]

# Save generated theme registration.

write_json(report_path, report)

print("PASS: Premium V2 theme registered")

# Restyle all visual surfaces.

cards = 0
visuals = 0
exact_count_cards = 0
currency_cards = 0
decimal_cards = 0
percentage_cards = 0

details = []
page_counts = Counter()

for page_path in sorted(PAGES.glob("*/page.json")):

    page = read_json(page_path)

    page_name = page["displayName"]

    visual_paths = sorted(
        (page_path.parent / "visuals")
        .glob("*/visual.json")
    )

    for path in visual_paths:

        definition = read_json(path)

        visual = definition["visual"]
        kind = visual["visualType"]

        container = visual.setdefault(
            "visualContainerObjects", {}
        )

        set_properties(
            container,
            "background",
            {
                "show": boolean(True),
                "color": color(C["visual"]),
                "transparency": number(0)
            }
        )

        set_properties(
            container,
            "border",
            {
                "show": boolean(True),
                "color": color(C["border"]),
                "radius": number(10)
            }
        )

        set_properties(
            container,
            "title",
            {
                "fontColor": color(C["text_primary"]),
                "fontFamily": string("Segoe UI Semibold"),
                "fontSize": number(14)
            }
        )

        visuals += 1

        if kind not in {"card", "cardVisual"}:
            write_json(path, definition)
            continue

        # Resolve the bound semantic model measure.

        query_state = visual["query"]["queryState"]

        projections = [
            projection
            for role in query_state.values()
            for projection in role.get("projections", [])
        ]

        measure_projections = [
            projection
            for projection in projections
            if "Measure" in projection.get("field", {})
        ]

        if len(measure_projections) != 1:
            raise ValueError(
                f"Unexpected card measure count: {path}"
            )

        projection = measure_projections[0]

        measure = projection[
            "field"
        ]["Measure"]["Property"]

        if measure not in measure_colors:
            raise ValueError(
                f"Missing semantic color: {measure}"
            )

        accent = measure_colors[measure]

        objects = visual.setdefault("objects", {})

        # Numeric display policy.

        if measure in currency_measures:

            display_units = 0
            precision = 2
            currency_cards += 1

        elif measure in percentage_measures:

            display_units = 1
            precision = 2
            percentage_cards += 1

        elif measure in decimal_measures:

            display_units = 1
            precision = 2
            decimal_cards += 1

        else:

            display_units = 1
            precision = 0
            exact_count_cards += 1

        # Premium card container.

        set_properties(
            container,
            "background",
            {
                "show": boolean(True),
                "color": color(C["visual"]),
                "transparency": number(0)
            }
        )

        set_properties(
            container,
            "border",
            {
                "show": boolean(True),
                "color": color(C["border"]),
                "radius": number(10)
            }
        )

        set_properties(
            container,
            "title",
            {
                "show": boolean(True),
                "fontColor": color(C["text_secondary"]),
                "fontSize": number(13),
                "fontFamily": string("Segoe UI Semibold")
            }
        )

        # Retain existing descriptive titles.
        # Shorten selected titles where appropriate.

        for entry in container.get("title", []):

            properties = entry.get("properties", {})

            current = (
                properties.get("text", {})
                .get("expr", {})
                .get("Literal", {})
                .get("Value", "")
                .strip("'")
            )

            if current in short_titles:
                properties["text"] = string(
                    short_titles[current]
                )

        if kind == "cardVisual":

            # Native modern Power BI card.

            value_properties = {
                "fontColor": color(accent),
                "fontFamily": string("Segoe UI Semibold"),
                "fontSize": number(31),
                "bold": boolean(True),
                "labelDisplayUnits": number(display_units),
                "labelPrecision": number(precision)
            }

            set_properties(
                objects,
                "value",
                value_properties
            )

            # Apply display settings to the specific measure.

            query_ref = projection.get("queryRef")

            if query_ref:

                value_entries = objects["value"]

                selected = next(
                    (
                        item for item in value_entries
                        if item.get("selector", {}).get(
                            "metadata"
                        ) == query_ref
                    ),
                    None
                )

                if selected is None:

                    value_entries.append({
                        "selector": {
                            "metadata": query_ref
                        },
                        "properties": dict(
                            value_properties
                        )
                    })

                else:

                    selected.setdefault(
                        "properties", {}
                    ).update(value_properties)

            # Hide redundant internal category text.

            set_properties(
                objects,
                "label",
                {
                    "show": boolean(False),
                    "fontColor": color(
                        C["text_secondary"]
                    )
                }
            )

            set_properties(
                objects,
                "cardCalloutArea",
                {
                    "backgroundFillColor": color(
                        C["visual"]
                    ),
                    "backgroundTransparency": number(100),
                    "rectangleRoundedCurve": number(10)
                }
            )

        else:

            # Legacy single-value card fallback.

            set_properties(
                objects,
                "labels",
                {
                    "color": color(accent),
                    "fontSize": number(31),
                    "fontFamily": string(
                        "Segoe UI Semibold"
                    ),
                    "labelDisplayUnits": number(
                        display_units
                    ),
                    "labelPrecision": number(precision)
                }
            )

            set_properties(
                objects,
                "categoryLabels",
                {
                    "show": boolean(False)
                }
            )

        write_json(path, definition)

        cards += 1
        page_counts[page_name] += 1

        details.append({
            "page": page_name,
            "measure": measure,
            "visual_type": kind,
            "accent": accent,
            "display_units": display_units,
            "precision": precision,
            "visual_id": definition["name"]
        })

        print(
            f"{measure:<31} "
            f"{accent:<10} "
            "UPDATED"
        )

assert cards == 36, (
    f"Expected 36 cards, found {cards}"
)

assert visuals == 73, (
    f"Expected 73 visuals, found {visuals}"
)

summary = {
    "design_version": "2.0.0",
    "theme_registered": theme_name,
    "visual_surfaces_updated": visuals,
    "kpi_cards_updated": cards,
    "exact_count_cards": exact_count_cards,
    "compact_currency_cards": currency_cards,
    "percentage_cards": percentage_cards,
    "decimal_cards": decimal_cards,
    "pages": dict(page_counts),
    "backup": str(backup),
    "desktop_rendering_verified": False,
    "details": details
}

write_json(
    DESIGN / "premium_kpi_summary.json",
    summary
)

print("=" * 80)

for name, count in page_counts.items():
    print(f"{name:<35} {count} cards")

print("-" * 80)
print(f"Visual surfaces updated: {visuals}")
print(f"Premium KPI cards updated: {cards}")
print(f"Exact count cards: {exact_count_cards}")
print(f"Compact currency cards: {currency_cards}")
print(f"Percentage cards: {percentage_cards}")
print(f"Decimal cards: {decimal_cards}")
print("Premium theme: REGISTERED")
print("Semantic measure colors: CONFIGURED")
print("Original data bindings: PRESERVED")
print("Premium KPI redesign completed.")
print("Desktop rendering validation pending.")
