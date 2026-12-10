from pathlib import Path
from datetime import datetime, timezone
from itertools import combinations
from collections import Counter
from urllib.parse import urlparse
from copy import deepcopy
import hashlib
import json
import shutil
import os

import requests
from referencing import Registry, Resource
from jsonschema.validators import validator_for

# ==========================================================
# NEXUSDW V3 - COMPLETE WHITE DASHBOARD REDESIGN
# ==========================================================

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"
PROJECT = BASE / "NexusDW"
REPORT = PROJECT / "NexusDW.Report"
MODEL = PROJECT / "NexusDW.SemanticModel"
DESIGN = BASE / "design_system"

DESIGN.mkdir(parents=True, exist_ok=True)

STAMP = datetime.now().strftime("%Y%m%d_%H%M%S")

BACKUP = (
    ROOT / "data/processed/powerbi_backups"
    / f"before_white_v3_{STAMP}"
)

STAGING = (
    ROOT / "data/processed/powerbi_backups"
    / f"staging_white_v3_{STAMP}"
)

if not (PROJECT / "NexusDW.pbip").is_file():
    raise FileNotFoundError("NexusDW.pbip not found")

shutil.copytree(REPORT, BACKUP)
shutil.copytree(REPORT, STAGING)

PAGES = STAGING / "definition/pages"

print("=" * 85)
print("NEXUSDW V3 - CLEAN WHITE ENTERPRISE REDESIGN")
print("=" * 85)
print(f"Backup: {BACKUP}")

# ==========================================================
# DESIGN SYSTEM
# ==========================================================

C = {
    "white": "#FFFFFF",
    "surface": "#F8FAFC",
    "border": "#E2E8F0",
    "grid": "#E2E8F0",
    "text": "#0F172A",
    "secondary": "#475569",
    "muted": "#64748B",
    "blue": "#2563EB",
    "teal": "#0D9488",
    "green": "#059669",
    "red": "#DC2626",
    "amber": "#D97706",
    "purple": "#7C3AED",
    "orange": "#EA580C",
    "sky": "#0284C7",
    "slate": "#64748B"
}

PAGE_SPECS = {

    "Executive Overview": {
        "title": "Executive Overview",
        "subtitle": (
            "Historical retail and simulated operations | "
            "Dec 2009 - Dec 2011"
        ),
        "accent": C["blue"],
        "number": 1
    },

    "Sales Intelligence": {
        "title": "Sales Performance",
        "subtitle": (
            "Historical retail transactions | "
            "December 2011 is a partial month"
        ),
        "accent": C["blue"],
        "number": 2
    },

    "Inventory Intelligence": {
        "title": "Inventory & Warehouses",
        "subtitle": "Simulated inventory and warehouse operations",
        "accent": C["teal"],
        "number": 3
    },

    "Logistics Intelligence": {
        "title": "Logistics & Delivery",
        "subtitle": "Simulated shipments and carrier performance",
        "accent": C["blue"],
        "number": 4
    },

    "Financial Intelligence": {
        "title": "Financial Performance",
        "subtitle": "Simulated financial ledger | Not business profit",
        "accent": C["orange"],
        "number": 5
    },

    "Procurement Intelligence": {
        "title": "Procurement & Suppliers",
        "subtitle": "Simulated purchase orders and supplier operations",
        "accent": C["purple"],
        "number": 6
    },

    "Data Quality and Engineering": {
        "title": "Data Quality & Engineering",
        "subtitle": (
            "Measured validation results and local "
            "warm-cache SQL benchmarks"
        ),
        "accent": C["teal"],
        "number": 7
    }
}

MEASURE_LABELS = {
    "Gross Sales": "Gross sales",
    "Net Merchandise Sales": "Net sales",
    "Sales Orders": "Sales orders",
    "Known Customers": "Known customers",
    "Units Sold": "Units sold",
    "Average Order Value": "Average order value",
    "Closing Units Full Period": "Closing inventory",
    "Capacity Utilization": "Capacity utilization",
    "Inventory Movements": "Stock movements",
    "Inventory Damage Value": "Damage value",
    "Inventory Net Movement": "Net stock movement",
    "Completed Shipments": "Total shipments",
    "On Time Shipments": "On-time shipments",
    "Late Shipments": "Late shipments",
    "On Time Delivery Rate": "On-time delivery",
    "Total Shipping Cost": "Shipping cost",
    "Average Delivery Hours": "Avg. delivery hours",
    "Simulated Expenses": "Total expenses",
    "Simulated Other Income": "Other income",
    "Net Ledger Amount": "Net ledger balance",
    "Financial Transactions": "Transactions",
    "Purchase Orders": "Purchase orders",
    "Ordered Value": "Ordered value",
    "Accepted Value": "Accepted value",
    "Outstanding Value": "Outstanding value",
    "Fulfillment Rate": "Fulfillment rate",
    "Supplier Rejection Rate": "Rejection rate",
    "Passed dbt Tests": "Passed dbt tests",
    "Verified Export Files": "Verified exports",
    "Cross Format Comparisons": "Data comparisons",
    "Benchmark Scenarios": "Benchmark scenarios",
    "Merchandise Cancellations": "Cancellations",
    "Gold Median Time": "Gold query time (ms)",
    "Mart Median Time": "Mart query time (ms)",
    "Observed Speedup": "Query speedup (x)"
}

MEASURE_COLORS = {
    "Gross Sales": C["blue"],
    "Net Merchandise Sales": C["teal"],
    "Sales Orders": C["purple"],
    "Known Customers": C["teal"],
    "Units Sold": C["blue"],
    "Average Order Value": C["blue"],
    "Merchandise Cancellations": C["red"],

    "Closing Units Full Period": C["teal"],
    "Capacity Utilization": C["teal"],
    "Inventory Movements": C["blue"],
    "Inventory Net Movement": C["blue"],
    "Inventory Damage Value": C["red"],

    "Completed Shipments": C["blue"],
    "On Time Shipments": C["green"],
    "Late Shipments": C["red"],
    "On Time Delivery Rate": C["teal"],
    "Total Shipping Cost": C["blue"],
    "Average Delivery Hours": C["amber"],

    "Simulated Expenses": C["orange"],
    "Simulated Other Income": C["green"],
    "Net Ledger Amount": C["text"],
    "Financial Transactions": C["blue"],

    "Purchase Orders": C["purple"],
    "Ordered Value": C["blue"],
    "Accepted Value": C["green"],
    "Outstanding Value": C["amber"],
    "Fulfillment Rate": C["teal"],
    "Supplier Rejection Rate": C["red"],

    "Passed dbt Tests": C["green"],
    "Verified Export Files": C["green"],
    "Cross Format Comparisons": C["blue"],
    "Benchmark Scenarios": C["purple"],
    "Gold Median Time": C["slate"],
    "Mart Median Time": C["teal"],
    "Observed Speedup": C["teal"]
}

CATEGORY_COLORS = {

    "ON_TIME": C["green"],
    "LATE": C["red"],

    "RECEIVED": C["green"],
    "PARTIALLY_RECEIVED": C["blue"],
    "PENDING": C["amber"],
    "CANCELLED": C["red"],

    "SALE": C["blue"],
    "RECEIPT": C["green"],
    "RETURN": C["amber"],
    "DAMAGE": C["red"],
    "ADJUSTMENT": C["purple"],

    "AIR": C["blue"],
    "ROAD": C["teal"],
    "SEA": C["purple"],

    "OPERATIONS": C["blue"],
    "MARKETING": C["purple"],
    "LOGISTICS": C["teal"],
    "FINANCE": C["sky"],
    "ADMINISTRATION": C["amber"],

    "WAREHOUSE_EXPENSE": C["orange"],
    "MARKETING_EXPENSE": C["purple"],
    "INVENTORY_LOSS": C["red"],
    "ADMIN_EXPENSE": C["amber"],
    "SHIPPING_EXPENSE": C["blue"],
    "PAYMENT_PROCESSING_FEE": C["teal"],
    "OTHER_INCOME": C["green"]
}

CHART_TITLES = {
    "Gross vs net merchandise sales": "Monthly gross and net sales",
    "Completed shipments by delivery status": "Delivery performance",
    "Purchase orders by order status": "Purchase order status",
    "Full-period closing stock by warehouse": "Closing stock by warehouse",
    "Gross merchandise sales by country": "Sales by country",
    "Sales orders trend": "Monthly sales orders",
    "Merchandise cancellations trend": "Monthly cancellation value",
    "Fulfillment rate trend": "Monthly fulfillment rate",
    "Outstanding value by warehouse": "Outstanding orders by warehouse",
    "Ordered vs accepted value": "Ordered and accepted value",
    "Inventory damage value by city": "Inventory damage by city",
    "Net inventory movement trend": "Monthly net stock movement",
    "Inventory movements by movement type": "Stock movement types",
    "Simulated other income trend": "Monthly other income",
    "Simulated expenses trend": "Monthly expenses",
    "Simulated expenses by department": "Expenses by department",
    "Simulated expenses by transaction type": "Expense categories",
    "On-time delivery rate by carrier": "Carrier delivery performance",
    "Shipping cost by transport mode": "Shipping cost by transport",
    "Completed shipments trend": "Monthly shipment volume",
    "Observed query speedup by benchmark": "Query acceleration (x)",
    "Gold median time by benchmark": "Gold query execution (ms)",
    "Mart median time by benchmark": "Mart query execution (ms)",
    "Engineering Validation Metrics": "Validation results"
}

CARD_ORDER = {

    "Executive Overview": [
        "Gross Sales",
        "Sales Orders",
        "Closing Units Full Period",
        "Completed Shipments",
        "On Time Delivery Rate",
        "Purchase Orders"
    ],

    "Sales Intelligence": [
        "Gross Sales",
        "Net Merchandise Sales",
        "Sales Orders",
        "Known Customers",
        "Average Order Value",
        "Units Sold"
    ],

    "Inventory Intelligence": [
        "Closing Units Full Period",
        "Capacity Utilization",
        "Inventory Movements",
        "Inventory Damage Value"
    ],

    "Logistics Intelligence": [
        "Completed Shipments",
        "On Time Shipments",
        "Late Shipments",
        "On Time Delivery Rate",
        "Total Shipping Cost",
        "Average Delivery Hours"
    ],

    "Financial Intelligence": [
        "Simulated Expenses",
        "Simulated Other Income",
        "Net Ledger Amount",
        "Financial Transactions"
    ],

    "Procurement Intelligence": [
        "Purchase Orders",
        "Ordered Value",
        "Accepted Value",
        "Outstanding Value",
        "Fulfillment Rate",
        "Supplier Rejection Rate"
    ],

    "Data Quality and Engineering": [
        "Passed dbt Tests",
        "Verified Export Files",
        "Cross Format Comparisons",
        "Benchmark Scenarios"
    ]
}

CHART_ORDER = {

    "Executive Overview": [
        "Monthly gross and net sales",
        "Delivery performance",
        "Closing stock by warehouse",
        "Purchase order status"
    ],

    "Sales Intelligence": [
        "Monthly gross and net sales",
        "Sales by country",
        "Monthly sales orders",
        "Monthly cancellation value"
    ],

    "Inventory Intelligence": [
        "Closing stock by warehouse",
        "Monthly net stock movement",
        "Stock movement types",
        "Inventory damage by city"
    ],

    "Logistics Intelligence": [
        "Monthly shipment volume",
        "Delivery performance",
        "Carrier delivery performance",
        "Shipping cost by transport"
    ],

    "Financial Intelligence": [
        "Monthly expenses",
        "Expenses by department",
        "Expense categories",
        "Monthly other income"
    ],

    "Procurement Intelligence": [
        "Ordered and accepted value",
        "Purchase order status",
        "Monthly fulfillment rate",
        "Outstanding orders by warehouse"
    ],

    "Data Quality and Engineering": [
        "Query acceleration (x)",
        "Validation results",
        "Gold query execution (ms)",
        "Mart query execution (ms)"
    ]
}

CURRENCY_MILLIONS = {
    "Gross Sales",
    "Net Merchandise Sales",
    "Inventory Damage Value",
    "Total Shipping Cost",
    "Simulated Expenses",
    "Simulated Other Income",
    "Net Ledger Amount",
    "Ordered Value",
    "Accepted Value",
    "Outstanding Value"
}

PERCENTAGES = {
    "Capacity Utilization",
    "On Time Delivery Rate",
    "Fulfillment Rate",
    "Supplier Rejection Rate",
    "Cancellation Value Rate"
}

DECIMALS = {
    "Average Order Value",
    "Average Delivery Hours",
    "Average Shipping Cost",
    "Gold Median Time",
    "Mart Median Time",
    "Observed Speedup"
}

# ==========================================================
# PBIR HELPERS
# ==========================================================

def read(path):
    return json.loads(
        path.read_text(encoding="utf-8-sig")
    )

def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

def lit(value):
    return {
        "expr": {
            "Literal": {
                "Value": value
            }
        }
    }

def text(value):
    return lit(
        "'" + value.replace("'", "''") + "'"
    )

def num(value):
    return lit(f"{value}D")

def flag(value):
    return lit("true" if value else "false")

def fill(value):
    return {
        "solid": {
            "color": text(value)
        }
    }

def props(values):
    return [{"properties": values}]

def fields(visual):

    output = []

    for role in visual.get(
        "query", {}
    ).get("queryState", {}).values():

        for projection in role.get("projections", []):

            field = projection.get("field", {})

            for kind in ["Measure", "Column"]:

                if kind in field:

                    output.append({
                        "kind": kind,
                        "name": field[kind]["Property"],
                        "projection": projection
                    })

    return output

def primary_measure(visual):

    measures = [
        field["name"]
        for field in fields(visual)
        if field["kind"] == "Measure"
    ]

    return measures[0] if measures else ""

def projection_signature(visual):

    return sorted(
        json.dumps(
            item["projection"]["field"],
            sort_keys=True
        )
        for item in fields(visual)
    )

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

def place(definition, x, y, w, h, z):

    definition["position"] = {
        "x": round(x, 2),
        "y": round(y, 2),
        "width": round(w, 2),
        "height": round(h, 2),
        "z": z,
        "tabOrder": z
    }

def container_style(title, card=False):

    return {

        "background": props({
            "show": flag(True),
            "color": fill(C["white"]),
            "transparency": num(0)
        }),

        "border": props({
            "show": flag(True),
            "color": fill(C["border"]),
            "radius": num(8)
        }),

        "title": props({
            "show": flag(True),
            "text": text(title),
            "fontColor": fill(
                C["secondary"] if card else C["text"]
            ),
            "fontSize": num(12 if card else 14),
            "fontFamily": text("Segoe UI Semibold")
        }),

        "dropShadow": props({
            "show": flag(False)
        })
    }

def selector_literals(node):

    result = []

    if isinstance(node, dict):

        literal = node.get("Literal")

        if isinstance(literal, dict):

            value = literal.get("Value")

            if isinstance(value, str):
                result.append(
                    value.strip("'").upper()
                )

        for value in node.values():
            result.extend(selector_literals(value))

    elif isinstance(node, list):

        for value in node:
            result.extend(selector_literals(value))

    return result

def new_textbox(
    page_id, role, content, x, y, w, h,
    size, color, bold, z
):

    name = hashlib.sha1(
        f"{page_id}:white_v3:{role}".encode()
    ).hexdigest()[:20]

    style = {
        "fontFamily": "Segoe UI",
        "fontSize": f"{size}pt",
        "color": color
    }

    if bold:
        style["fontWeight"] = "bold"

    definition = {

        "$schema": (
            "https://developer.microsoft.com/"
            "json-schemas/fabric/item/report/definition/"
            "visualContainer/2.7.0/schema.json"
        ),

        "name": name,

        "visual": {

            "visualType": "textbox",

            "objects": {
                "general": props({
                    "paragraphs": [{
                        "horizontalTextAlignment": "left",
                        "textRuns": [{
                            "value": content,
                            "textStyle": style
                        }]
                    }]
                })
            },

            "visualContainerObjects": {

                "background": props({
                    "show": flag(False)
                }),

                "border": props({
                    "show": flag(False)
                }),

                "title": props({
                    "show": flag(False)
                })
            }
        }
    }

    place(definition, x, y, w, h, z)

    return definition

# ==========================================================
# WHITE THEME
# ==========================================================

theme_name = "NexusDW-White-V3.json"

theme = {
    "name": "NexusDW White V3",

    "dataColors": [
        C["blue"],
        C["teal"],
        C["purple"],
        C["green"],
        C["amber"],
        C["red"],
        C["orange"],
        C["sky"]
    ],

    "background": C["white"],
    "foreground": C["text"],
    "tableAccent": C["blue"],

    "good": C["green"],
    "neutral": C["amber"],
    "bad": C["red"],

    "textClasses": {

        "callout": {
            "fontFace": "Segoe UI Semibold",
            "fontSize": 30,
            "color": C["text"]
        },

        "title": {
            "fontFace": "Segoe UI Semibold",
            "fontSize": 14,
            "color": C["text"]
        },

        "header": {
            "fontFace": "Segoe UI",
            "fontSize": 12,
            "color": C["secondary"]
        },

        "label": {
            "fontFace": "Segoe UI",
            "fontSize": 11,
            "color": C["secondary"]
        }
    }
}

theme_file = (
    STAGING / "StaticResources/RegisteredResources"
    / theme_name
)

write(theme_file, theme)
write(DESIGN / theme_name, theme)

report_path = STAGING / "definition/report.json"
report = read(report_path)

collection = report["themeCollection"]

custom = deepcopy(collection.get("customTheme", {}))

old_theme_name = custom.get("name")

custom["name"] = theme_name
custom["type"] = "RegisteredResources"

collection["customTheme"] = custom

registered = next(
    (
        package
        for package in report.get("resourcePackages", [])
        if package.get("name") == "RegisteredResources"
    ),
    None
)

if registered is None:
    raise RuntimeError("RegisteredResources package not found")

items = registered.get("items", [])

old_item = next(
    (
        item for item in items
        if item.get("name") == old_theme_name
    ),
    None
)

if old_item is None:
    raise RuntimeError("Existing custom theme resource not found")

new_item = deepcopy(old_item)
new_item["name"] = theme_name
new_item["path"] = theme_name

registered["items"] = [
    item for item in items
    if item.get("name") not in {
        old_theme_name, theme_name
    }
] + [new_item]

write(report_path, report)

print("PASS: White theme registered")

# ==========================================================
# CARD REDESIGN
# ==========================================================

def redesign_card(definition):

    visual = definition["visual"]

    measure = primary_measure(visual)

    if not measure:
        raise RuntimeError("Card has no measure")

    original_signature = projection_signature(visual)

    projections = [
        deepcopy(item["projection"])
        for item in fields(visual)
        if item["kind"] == "Measure"
    ]

    if len(projections) != 1:
        raise RuntimeError("Unexpected card projection count")

    # Native single-value card:
    # removes the modern card's nested container.

    visual["visualType"] = "card"

    visual["query"]["queryState"] = {
        "Fields": {
            "projections": projections
        }
    }

    visual["query"].pop("sortDefinition", None)

    label = MEASURE_LABELS.get(measure, measure)

    if measure in CURRENCY_MILLIONS:
        units = 1000000
        precision = 2

    elif measure in PERCENTAGES or measure in DECIMALS:
        units = 1
        precision = 2

    else:
        units = 1
        precision = 0

    visual["objects"] = {

        "labels": props({
            "color": fill(C["text"]),
            "fontSize": num(29),
            "fontFamily": text("Segoe UI Semibold"),
            "labelDisplayUnits": num(units),
            "labelPrecision": num(precision)
        }),

        "categoryLabels": props({
            "show": flag(False)
        })
    }

    visual["visualContainerObjects"] = (
        container_style(label, card=True)
    )

    if projection_signature(visual) != original_signature:
        raise RuntimeError("Card measure binding changed")

# ==========================================================
# CHART REDESIGN
# ==========================================================

def redesign_chart(definition, page_name):

    visual = definition["visual"]
    kind = visual["visualType"]
    measure = primary_measure(visual)

    title = get_title(visual)
    title = CHART_TITLES.get(title, title)

    original = visual.get("objects", {})

    points = deepcopy(
        original.get("dataPoint", [])
    )

    palette = MEASURE_COLORS.get(
        measure,
        PAGE_SPECS[page_name]["accent"]
    )

    projection_colors = {}

    for item in fields(visual):

        if item["kind"] == "Measure":

            ref = item["projection"].get("queryRef")

            if ref:

                projection_colors[ref] = (
                    MEASURE_COLORS.get(
                        item["name"], palette
                    )
                )

    new_points = [
        {
            "properties": {
                "fill": fill(palette)
            }
        }
    ]

    for entry in points:

        selector = entry.get("selector")

        if not selector:
            continue

        metadata = selector.get("metadata")

        selected_color = projection_colors.get(
            metadata,
            palette
        )

        for value in selector_literals(selector):

            if value in CATEGORY_COLORS:

                selected_color = CATEGORY_COLORS[value]

        # Uniform amber for outstanding procurement.
        # Uniform teal for warehouse stock.

        if measure == "Outstanding Value":
            selected_color = C["amber"]

        elif measure == "Closing Units Full Period":
            selected_color = C["teal"]

        new_points.append({
            "selector": selector,
            "properties": {
                "fill": fill(selected_color)
            }
        })

    objects = {
        "dataPoint": new_points
    }

    measure_count = len([
        item for item in fields(visual)
        if item["kind"] == "Measure"
    ])

    is_donut = kind in {
        "donutChart", "pieChart"
    }

    is_line = kind in {
        "lineChart", "areaChart"
    }

    if not is_donut:

        objects["categoryAxis"] = props({
            "labelColor": fill(C["secondary"]),
            "fontSize": num(11),
            "showAxisTitle": flag(False)
        })

        objects["valueAxis"] = props({
            "labelColor": fill(C["secondary"]),
            "fontSize": num(11),
            "showAxisTitle": flag(False),
            "gridlineShow": flag(True),
            "gridlineColor": fill(C["grid"])
        })

    if is_line:

        objects["lineStyles"] = props({
            "strokeWidth": num(3)
        })

        # Explicit measure-level series colors.

        for ref, series_color in projection_colors.items():

            if not any(
                entry.get("selector", {}).get("metadata") == ref
                for entry in new_points
            ):

                new_points.append({
                    "selector": {
                        "metadata": ref
                    },
                    "properties": {
                        "fill": fill(series_color)
                    }
                })

    objects["legend"] = props({
        "show": flag(is_donut or measure_count > 1),
        "labelColor": fill(C["secondary"]),
        "fontSize": num(11),
        "showTitle": flag(False),
        "position": text(
            "Right" if is_donut else "Top"
        )
    })

    objects["labels"] = props({
        "show": flag(is_donut),
        "color": fill(C["secondary"]),
        "fontSize": num(11)
    })

    visual["objects"] = objects

    visual["visualContainerObjects"] = (
        container_style(title)
    )

# ==========================================================
# CLEAN DROPDOWN SLICERS
# ==========================================================

def redesign_slicer(definition):

    visual = definition["visual"]

    title = get_title(visual)

    original = visual.get("objects", {})

    objects = {
        key: deepcopy(value)
        for key, value in original.items()
        if key in {"general", "selection"}
    }

    objects["data"] = props({
        "mode": text("Dropdown")
    })

    objects["header"] = props({
        "show": flag(False)
    })

    objects["items"] = props({
        "fontColor": fill(C["text"]),
        "textSize": num(12),
        "background": fill(C["white"])
    })

    visual["objects"] = objects

    visual["visualContainerObjects"] = (
        container_style(title, card=True)
    )

# ==========================================================
# ENGINEERING TABLE
# ==========================================================

def redesign_table(definition):

    visual = definition["visual"]

    visual["objects"] = {

        "columnHeaders": props({
            "fontColor": fill(C["text"]),
            "backColor": fill(C["surface"]),
            "fontSize": num(12),
            "bold": flag(True)
        }),

        "values": props({
            "fontColorPrimary": fill(C["text"]),
            "fontColorSecondary": fill(C["secondary"]),
            "backColorPrimary": fill(C["white"]),
            "backColorSecondary": fill(C["surface"]),
            "fontSize": num(11)
        }),

        "grid": props({
            "gridVertical": flag(False),
            "gridHorizontal": flag(True),
            "gridHorizontalColor": fill(C["border"]),
            "rowPadding": num(5)
        })
    }

    visual["visualContainerObjects"] = (
        container_style("Validation results")
    )

# ==========================================================
# COMPLETE PAGE LAYOUT ENGINE
# ==========================================================

WIDTH = 1600
HEIGHT = 900
MARGIN = 24
GAP = 16
CONTENT_WIDTH = WIDTH - MARGIN * 2

counts = Counter()

original_bindings = {}
final_bindings = {}

page_summary = []

for page_path in sorted(PAGES.glob("*/page.json")):

    page = read(page_path)

    page_name = page["displayName"]
    page_id = page["name"]

    spec = PAGE_SPECS[page_name]

    visual_dir = page_path.parent / "visuals"

    cards = []
    slicers = []
    charts = []

    # Remove old V2 decorative elements.
    # Retain all analytical visual identities.

    for path in sorted(
        visual_dir.glob("*/visual.json")
    ):

        definition = read(path)

        visual = definition["visual"]
        kind = visual["visualType"]

        if kind == "textbox":

            shutil.rmtree(path.parent)
            counts["old_textboxes_removed"] += 1
            continue

        name = definition["name"]

        original_bindings[name] = (
            projection_signature(visual)
        )

        item = (path, definition)

        if kind in {"card", "cardVisual"}:

            redesign_card(definition)

            cards.append(item)
            counts["cards"] += 1

        elif kind == "slicer":

            redesign_slicer(definition)

            slicers.append(item)
            counts["slicers"] += 1

        elif kind == "tableEx":

            redesign_table(definition)

            charts.append(item)
            counts["tables"] += 1

        else:

            redesign_chart(definition, page_name)

            charts.append(item)
            counts["charts"] += 1

        final_bindings[name] = (
            projection_signature(
                definition["visual"]
            )
        )

    # Consistent visual order.

    order = CARD_ORDER[page_name]

    cards.sort(
        key=lambda item: (
            order.index(
                primary_measure(item[1]["visual"])
            )
            if primary_measure(
                item[1]["visual"]
            ) in order
            else 999
        )
    )

    chart_order = CHART_ORDER[page_name]

    charts.sort(
        key=lambda item: (
            chart_order.index(
                get_title(item[1]["visual"])
            )
            if get_title(
                item[1]["visual"]
            ) in chart_order
            else 999
        )
    )

    slicers.sort(
        key=lambda item: (
            0 if "month" in get_title(
                item[1]["visual"]
            ).lower() else 1,
            get_title(item[1]["visual"])
        )
    )

    assert len(charts) == 4

    # Pure white page canvas.

    page["width"] = WIDTH
    page["height"] = HEIGHT

    page_objects = page.setdefault("objects", {})

    page_objects["background"] = props({
        "color": fill(C["white"]),
        "transparency": num(0)
    })

    page_objects["outspace"] = props({
        "color": fill(C["white"]),
        "transparency": num(0)
    })

    # Minimal header - only two native text boxes.
    # Taller boxes prevent the V2 heading clipping.

    heading = new_textbox(
        page_id,
        "heading",
        spec["title"],
        24, 12, 1552, 55,
        25, C["text"], True, 100
    )

    subtitle = new_textbox(
        page_id,
        "subtitle",
        spec["subtitle"],
        24, 67, 1552, 34,
        11, C["secondary"], False, 200
    )

    decorations = [
        heading,
        subtitle
    ]

    # KPI cards with ample room for large values.

    card_y = 112
    card_height = 116

    card_width = (
        CONTENT_WIDTH - GAP * (len(cards) - 1)
    ) / len(cards)

    for i, (path, definition) in enumerate(cards):

        place(
            definition,
            MARGIN + i * (card_width + GAP),
            card_y,
            card_width,
            card_height,
            1000 + i * 100
        )

    # Compact filter row.
    # No oversized blank sections.

    if slicers:

        slicer_y = 244
        slicer_height = 68

        slicer_width = min(
            410,
            (
                CONTENT_WIDTH
                - GAP * (len(slicers) - 1)
            ) / len(slicers)
        )

        for i, (path, definition) in enumerate(slicers):

            place(
                definition,
                MARGIN + i * (slicer_width + GAP),
                slicer_y,
                slicer_width,
                slicer_height,
                2000 + i * 100
            )

        chart_top = 328

    else:

        chart_top = 244

    # Main analytical charts fill the remaining canvas.

    chart_bottom = 876

    chart_height = (
        chart_bottom - chart_top - GAP
    ) / 2

    chart_width = (
        CONTENT_WIDTH - GAP
    ) / 2

    if page_name == "Executive Overview":

        wide = 950

        narrow = CONTENT_WIDTH - GAP - wide

        layout = [
            (MARGIN, chart_top, wide, chart_height),

            (
                MARGIN + wide + GAP,
                chart_top,
                narrow,
                chart_height
            ),

            (
                MARGIN,
                chart_top + chart_height + GAP,
                chart_width,
                chart_height
            ),

            (
                MARGIN + chart_width + GAP,
                chart_top + chart_height + GAP,
                chart_width,
                chart_height
            )
        ]

    else:

        layout = [

            (
                MARGIN + (i % 2) * (chart_width + GAP),

                chart_top
                + (i // 2) * (chart_height + GAP),

                chart_width,

                chart_height
            )

            for i in range(4)
        ]

    for i, (path, definition) in enumerate(charts):

        place(
            definition,
            *layout[i],
            3000 + i * 100
        )

    all_items = cards + slicers + charts

    all_definitions = [
        definition
        for path, definition in all_items
    ] + decorations

    # Verify boundaries.

    for definition in all_definitions:

        p = definition["position"]

        if not (
            p["x"] >= 0
            and p["y"] >= 0
            and p["width"] > 0
            and p["height"] > 0
            and p["x"] + p["width"] <= WIDTH + 0.02
            and p["y"] + p["height"] <= HEIGHT + 0.02
        ):

            raise ValueError(
                f"Invalid layout: {page_name}"
            )

        counts["boundary_checks"] += 1

    # Verify no overlapping visual containers.

    for first, second in combinations(
        all_definitions, 2
    ):

        a = first["position"]
        b = second["position"]

        overlap = (
            a["x"] < b["x"] + b["width"] - 0.02
            and a["x"] + a["width"] > b["x"] + 0.02
            and a["y"] < b["y"] + b["height"] - 0.02
            and a["y"] + a["height"] > b["y"] + 0.02
        )

        if overlap:

            raise ValueError(
                f"Visual overlap: {page_name}"
            )

        counts["overlap_checks"] += 1

    write(page_path, page)

    for path, definition in all_items:

        write(path, definition)

    for definition in decorations:

        write(
            visual_dir
            / definition["name"]
            / "visual.json",
            definition
        )

    counts["pages"] += 1
    counts["new_textboxes"] += len(decorations)

    page_summary.append({
        "page": page_name,
        "cards": len(cards),
        "slicers": len(slicers),
        "charts_and_tables": len(charts),
        "textboxes": len(decorations),
        "total_visuals": len(all_definitions)
    })

    print(
        f"PASS: {page_name:<32} "
        f"{len(all_definitions):>2} clean visuals"
    )

# ==========================================================
# REGRESSION AND STRUCTURAL VALIDATION
# ==========================================================

assert counts["pages"] == 7
assert counts["cards"] == 36
assert counts["charts"] == 27
assert counts["slicers"] == 9
assert counts["tables"] == 1
assert counts["new_textboxes"] == 14

assert len(original_bindings) == 73
assert original_bindings == final_bindings

visual_count = len(list(
    PAGES.glob("*/visuals/*/visual.json")
))

assert visual_count == 87

print("-" * 85)
print("PASS: All 73 analytical field bindings preserved")
print("PASS: All 87 visual boundaries")
print("PASS: Zero overlapping visuals")

# ==========================================================
# MICROSOFT SCHEMA VALIDATION
# ==========================================================

session = requests.Session()
cache = {}

allowed_hosts = {
    "developer.microsoft.com",
    "json-schema.org",
    "www.json-schema.org",
    "raw.githubusercontent.com"
}

def fetch_schema(uri):

    if uri not in cache:

        if urlparse(uri).hostname not in allowed_hosts:
            raise ValueError("Unapproved schema host")

        response = session.get(uri, timeout=30)

        response.raise_for_status()

        cache[uri] = response.json()

    return cache[uri]

registry = Registry(
    retrieve=lambda uri: Resource.from_contents(
        fetch_schema(uri)
    )
)

schema_errors = []
unavailable = []

known_missing_schemas = {
    (
        "https://developer.microsoft.com/json-schemas/"
        "fabric/item/report/definition/"
        "visualContainer/2.15.0/schema.json"
    ),
    (
        "https://developer.microsoft.com/json-schemas/"
        "fabric/item/report/definition/"
        "report/3.4.0/schema.json"
    )
}

print()
print("VALIDATING WHITE V3 REPORT")
print("=" * 85)

for path in sorted(STAGING.rglob("*.json")):

    if ".pbi" in path.parts:
        continue

    document = read(path)

    uri = document.get("$schema")

    if not uri:

        counts["no_declared_schema"] += 1
        continue

    try:

        schema = fetch_schema(uri)

        validator = validator_for(schema)(
            schema,
            registry=registry
        )

        errors = list(
            validator.iter_errors(document)
        )

        if errors:

            for error in errors:

                schema_errors.append(
                    f"{path.relative_to(STAGING)}: "
                    f"{error.json_path}: "
                    f"{error.message}"
                )

        else:

            counts["schemas_passed"] += 1

    except requests.HTTPError as error:

        status = (
            error.response.status_code
            if error.response is not None
            else None
        )

        if (
            status == 404
            and uri in known_missing_schemas
        ):

            unavailable.append({
                "file": str(
                    path.relative_to(STAGING)
                ),
                "schema": uri,
                "reason": "Known HTTP 404"
            })

        else:

            schema_errors.append(
                f"Schema retrieval failed: {error}"
            )

    except Exception as error:

        schema_errors.append(
            f"{path.relative_to(STAGING)}: {error}"
        )

if schema_errors:

    print("REDESIGN BLOCKED BY VALIDATION")

    for error in schema_errors[:20]:
        print(error)

    print("Original report has NOT been replaced.")
    print(f"Staging directory: {STAGING}")

    raise SystemExit(1)

print(
    f"Declared schemas passed: "
    f"{counts['schemas_passed']}"
)

print(
    f"Known unavailable schemas: "
    f"{len(unavailable)}"
)

# ==========================================================
# SAFE DEPLOYMENT
# ==========================================================

def model_hashes():

    return {
        str(path.relative_to(MODEL)):
            hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

        for path in MODEL.rglob("*.tmdl")
    }

model_before = model_hashes()

if not model_before:
    raise RuntimeError("Semantic model missing")

# Replace only the Report folder.
# Leave the semantic model completely untouched.

old_report = REPORT.with_name(
    f"NexusDW.Report.rollback_{STAMP}"
)

REPORT.rename(old_report)

try:

    shutil.move(
        str(STAGING),
        str(REPORT)
    )

    if model_hashes() != model_before:
        raise RuntimeError("Semantic model changed")

except Exception:

    if REPORT.exists():
        shutil.rmtree(REPORT)

    old_report.rename(REPORT)

    raise

else:

    shutil.rmtree(old_report)

# ==========================================================
# FINAL REDESIGN AUDIT
# ==========================================================

summary = {

    "project": "NexusDW",

    "design_version": "3.0.0",

    "style": "Clean white enterprise dashboard",

    "generated_at_utc": datetime.now(
        timezone.utc
    ).isoformat(),

    "pages": 7,
    "analytical_visuals": 73,
    "total_visuals": visual_count,

    "cards": counts["cards"],
    "charts": counts["charts"],
    "slicers": counts["slicers"],
    "tables": counts["tables"],

    "old_decorations_removed":
        counts["old_textboxes_removed"],

    "new_textboxes": 14,

    "visual_overlaps": 0,

    "original_field_bindings_preserved": True,

    "semantic_model_unchanged": True,

    "schemas_passed": counts["schemas_passed"],

    "schema_errors": schema_errors,

    "unavailable_schemas": unavailable,

    "backup": str(BACKUP),

    "page_details": page_summary,

    "desktop_rendering_verified": False,

    "status": "READY_FOR_DESKTOP_TEST"
}

write(
    DESIGN / "white_v3_redesign_summary.json",
    summary
)

print()
print("=" * 85)
print("NEXUSDW V3 REDESIGN COMPLETE")
print("=" * 85)

print("Background: PURE WHITE")
print("Report pages: 7")
print("Clean KPI cards: 36")
print("Redesigned charts: 27")
print("Dropdown slicers: 9")
print("Engineering table: 1")
print("Minimal headings and subtitles: 14")
print("Total visual elements: 87")
print("Analytical field bindings preserved: 73/73")
print("Semantic model: UNCHANGED")
print("Visual overlaps: 0")
print("Actual schema failures: 0")

print(
    f"Unavailable schemas: {len(unavailable)}"
)

print(f"Backup: {BACKUP}")

print()
print("Launching redesigned NexusDW V3...")

os.startfile(
    str(PROJECT / "NexusDW.pbip")
)

print("Power BI Desktop launch requested.")
print("Final visual verification required.")
