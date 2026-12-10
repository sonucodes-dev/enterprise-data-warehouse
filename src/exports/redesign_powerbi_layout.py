from pathlib import Path
from datetime import datetime
from itertools import combinations
import hashlib
import json
import shutil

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
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

tokens = read_json(DESIGN / "design_tokens.json")
C = tokens["colors"]

backup = (
    ROOT / "data/processed/powerbi_backups"
    / ("before_layout_v2_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
)

shutil.copytree(REPORT, backup)

WIDTH = 1600
HEIGHT = 900
MARGIN = 24
GAP = 16
CONTENT_WIDTH = WIDTH - MARGIN * 2

def literal(value):
    return {"expr": {"Literal": {"Value": value}}}

def number(value):
    return literal(f"{value}D")

def boolean(value):
    return literal("true" if value else "false")

def color(value):
    return {
        "solid": {
            "color": literal("'" + value + "'")
        }
    }

def position(x, y, width, height, z):

    return {
        "x": round(x, 2),
        "y": round(y, 2),
        "z": z,
        "width": round(width, 2),
        "height": round(height, 2),
        "tabOrder": z
    }

def textbox(page_id, role, text, x, y, w, h,
            font_size, font_color, z,
            bold=False, alignment="left"):

    name = hashlib.sha1(
        f"{page_id}:premium_v2:{role}".encode()
    ).hexdigest()[:20]

    style = {
        "fontFamily": "Segoe UI",
        "fontSize": f"{font_size}pt",
        "color": font_color
    }

    if bold:
        style["fontWeight"] = "bold"

    return {
        "$schema": (
            "https://developer.microsoft.com/"
            "json-schemas/fabric/item/report/definition/"
            "visualContainer/2.7.0/schema.json"
        ),

        "name": name,

        "position": position(x, y, w, h, z),

        "visual": {
            "visualType": "textbox",

            "objects": {
                "general": [{
                    "properties": {
                        "paragraphs": [{
                            "horizontalTextAlignment": alignment,

                            "textRuns": [{
                                "value": text,
                                "textStyle": style
                            }]
                        }]
                    }
                }]
            },

            "visualContainerObjects": {
                "background": [{
                    "properties": {
                        "show": boolean(False)
                    }
                }],

                "border": [{
                    "properties": {
                        "show": boolean(False)
                    }
                }],

                "title": [{
                    "properties": {
                        "show": boolean(False)
                    }
                }]
            }
        }
    }

def move_visual(item, x, y, w, h, z):

    path, definition = item

    definition["position"] = position(
        x, y, w, h, z
    )

def visual_order(item):

    p = item[1]["position"]

    return (p["y"], p["x"])

def measure_name(item):

    visual = item[1]["visual"]

    for role in visual.get(
        "query", {}
    ).get("queryState", {}).values():

        for projection in role.get("projections", []):

            field = projection.get("field", {})

            if "Measure" in field:
                return field["Measure"]["Property"]

    return ""

preferred_card_order = {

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
        "Units Sold",
        "Average Order Value"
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

print("NEXUSDW PREMIUM V2 LAYOUT ENGINE")
print("=" * 80)
print(f"Backup: {backup}")

original_count = 0
decorative_count = 0
page_count = 0
details = []

for page_path in sorted(PAGES.glob("*/page.json")):

    page = read_json(page_path)

    page_name = page["displayName"]
    page_id = page["name"]

    spec = tokens["pages"][page_name]
    accent = spec["accent"]

    visual_dir = page_path.parent / "visuals"

    existing = []

    for path in sorted(
        visual_dir.glob("*/visual.json")
    ):

        definition = read_json(path)

        # Supports repeat execution without duplicating
        # the generated decorative text boxes.

        if definition["visual"]["visualType"] == "textbox":
            continue

        existing.append((path, definition))

    cards = sorted(
        [
            item for item in existing
            if item[1]["visual"]["visualType"]
            in {"card", "cardVisual"}
        ],
        key=visual_order
    )

    slicers = sorted(
        [
            item for item in existing
            if item[1]["visual"]["visualType"] == "slicer"
        ],
        key=visual_order
    )

    charts = sorted(
        [
            item for item in existing
            if item[1]["visual"]["visualType"]
            not in {"card", "cardVisual", "slicer"}
        ],
        key=visual_order
    )

    order = preferred_card_order[page_name]

    cards.sort(
        key=lambda item: (
            order.index(measure_name(item))
            if measure_name(item) in order
            else len(order)
        )
    )

    if len(charts) != 4:
        raise ValueError(
            f"Unexpected analytical visual count: "
            f"{page_name}: {len(charts)}"
        )

    # Enforce consistent page dimensions.

    page["width"] = WIDTH
    page["height"] = HEIGHT

    objects = page.setdefault("objects", {})

    objects["background"] = [{
        "properties": {
            "color": color(C["canvas"]),
            "transparency": number(0)
        }
    }]

    objects["outspace"] = [{
        "properties": {
            "color": color(C["canvas"]),
            "transparency": number(0)
        }
    }]

    # Branded header system.

    brand = textbox(
        page_id, "brand",
        "NEXUSDW  /  ENTERPRISE INTELLIGENCE",
        24, 12, 1150, 30,
        13, accent, 1000, True
    )

    heading = textbox(
        page_id, "heading",
        spec["title"],
        24, 42, 1100, 48,
        28, C["text_primary"], 1100, True
    )

    subtitle = textbox(
        page_id, "subtitle",
        spec["subtitle"],
        24, 90, 1100, 30,
        12, C["text_secondary"], 1200
    )

    page_number = textbox(
        page_id, "page_number",
        f'{spec["number"]} / 07',
        1300, 12, 276, 30,
        13, accent, 1300, True, "right"
    )

    provenance = textbox(
        page_id, "provenance",
        spec["origin"],
        1150, 42, 426, 62,
        12, C["text_secondary"],
        1400, False, "right"
    )

    footer_left = textbox(
        page_id, "footer_left",
        "NEXUSDW  |  ENTERPRISE DATA WAREHOUSE",
        24, 862, 790, 28,
        10, C["text_muted"], 1500
    )

    footer_right = textbox(
        page_id, "footer_right",
        (
            "Local warm-cache benchmark results"
            if page_name == "Data Quality and Engineering"
            else "01 Dec 2009 - 09 Dec 2011  |  GBP"
        ),
        840, 862, 736, 28,
        10, C["text_muted"],
        1600, False, "right"
    )

    decorations = [
        brand,
        heading,
        subtitle,
        page_number,
        provenance,
        footer_left,
        footer_right
    ]

    # KPI cards: single aligned row.

    card_y = 132
    card_height = 112

    card_width = (
        CONTENT_WIDTH - GAP * (len(cards) - 1)
    ) / len(cards)

    for i, item in enumerate(cards):

        move_visual(
            item,
            MARGIN + i * (card_width + GAP),
            card_y,
            card_width,
            card_height,
            2000 + i * 100
        )

    # Compact filter row.
    # Dropdown behavior will be configured in Step 219E.

    if slicers:

        slicer_y = 260
        slicer_height = 100

        slicer_width = (
            CONTENT_WIDTH - GAP * (len(slicers) - 1)
        ) / len(slicers)

        slicer_width = min(slicer_width, 500)

        for i, item in enumerate(slicers):

            move_visual(
                item,
                MARGIN + i * (slicer_width + GAP),
                slicer_y,
                slicer_width,
                slicer_height,
                3000 + i * 100
            )

        chart_top = 376

    else:

        chart_top = 260

    # Analytical visual grid.

    chart_bottom = 846

    chart_height = (
        chart_bottom - chart_top - GAP
    ) / 2

    chart_width = (
        CONTENT_WIDTH - GAP
    ) / 2

    # Executive page uses a wider primary trend visual.

    if page_name == "Executive Overview":

        wide = 930
        narrow = CONTENT_WIDTH - GAP - wide

        chart_layout = [
            (
                MARGIN,
                chart_top,
                wide,
                chart_height
            ),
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

        chart_layout = [
            (
                MARGIN + (i % 2) * (chart_width + GAP),
                chart_top + (i // 2) * (chart_height + GAP),
                chart_width,
                chart_height
            )

            for i in range(4)
        ]

    for i, item in enumerate(charts):

        move_visual(
            item,
            *chart_layout[i],
            4000 + i * 100
        )

    # Validate every position before saving this page.

    all_visuals = [
        definition
        for path, definition in existing
    ] + decorations

    for definition in all_visuals:

        p = definition["position"]

        if (
            p["x"] < 0
            or p["y"] < 0
            or p["width"] <= 0
            or p["height"] <= 0
            or p["x"] + p["width"] > WIDTH + 0.01
            or p["y"] + p["height"] > HEIGHT + 0.01
        ):
            raise ValueError(
                f"Invalid visual boundary: "
                f"{page_name} / {definition['name']}"
            )

    for first, second in combinations(all_visuals, 2):

        a = first["position"]
        b = second["position"]

        overlap = (
            a["x"] < b["x"] + b["width"] - 0.01
            and a["x"] + a["width"] > b["x"] + 0.01
            and a["y"] < b["y"] + b["height"] - 0.01
            and a["y"] + a["height"] > b["y"] + 0.01
        )

        if overlap:
            raise ValueError(
                f"Visual overlap: {page_name} / "
                f"{first['name']} / {second['name']}"
            )

    # Save redesigned page and native analytical visuals.

    write_json(page_path, page)

    for path, definition in existing:

        write_json(path, definition)

    for definition in decorations:

        path = (
            visual_dir
            / definition["name"]
            / "visual.json"
        )

        write_json(path, definition)

    page_count += 1
    original_count += len(existing)
    decorative_count += len(decorations)

    details.append({
        "page": page_name,
        "accent": accent,
        "cards": len(cards),
        "slicers": len(slicers),
        "analytical_charts_and_tables": len(charts),
        "decorative_visuals": len(decorations),
        "total_visuals": len(all_visuals),
        "overlaps": 0,
        "boundary_status": "PASSED"
    })

    print(
        f"{page_name:<35} "
        f"{len(existing):>2} analytical + "
        f"{len(decorations)} branded elements"
    )

assert page_count == 7
assert original_count == 73
assert decorative_count == 49

# Configure page order using centralized design tokens.

metadata_path = PAGES / "pages.json"
metadata = read_json(metadata_path)

page_lookup = {}

for page_path in PAGES.glob("*/page.json"):

    page = read_json(page_path)

    page_lookup[page["displayName"]] = page["name"]

ordered_pages = sorted(
    tokens["pages"],
    key=lambda name: tokens["pages"][name]["number"]
)

metadata["pageOrder"] = [
    page_lookup[name]
    for name in ordered_pages
]

metadata["activePageName"] = page_lookup[
    "Executive Overview"
]

write_json(metadata_path, metadata)

summary = {
    "design_version": "2.0.0",
    "pages_redesigned": page_count,
    "original_visuals_preserved": original_count,
    "branded_text_elements": decorative_count,
    "total_visuals": original_count + decorative_count,
    "visual_overlaps": 0,
    "canvas_boundary_validation": "PASSED",
    "page_order_configured": True,
    "desktop_rendering_verified": False,
    "backup": str(backup),
    "details": details
}

write_json(
    DESIGN / "premium_layout_summary.json",
    summary
)

print("=" * 80)
print(f"Pages redesigned: {page_count}")
print(f"Original visuals preserved: {original_count}")
print(f"Branded text elements: {decorative_count}")
print(f"Total visual definitions: {original_count + decorative_count}")
print("Visual overlaps: 0")
print("Canvas boundary validation: PASSED")
print("Business page order: CONFIGURED")
print("Default page: Executive Overview")
print("Premium layout generation completed.")
print("Desktop rendering validation pending.")
