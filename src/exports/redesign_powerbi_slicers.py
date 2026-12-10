from pathlib import Path
from datetime import datetime
from itertools import combinations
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
    / ("before_slicer_v2_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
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

friendly_names = {
    "year_number": "Reporting year",
    "year_month": "Reporting month",
    "month_name": "Month",
    "full_date": "Reporting date",
    "country_name": "Country",
    "warehouse_id": "Warehouse",
    "city": "Warehouse city",
    "region": "Region",
    "carrier_id": "Carrier",
    "carrier_name": "Carrier",
    "transport_mode": "Transport mode",
    "service_type": "Service type",
    "supplier_id": "Supplier",
    "supplier_name": "Supplier",
    "department": "Department",
    "account_type": "Account category",
    "transaction_type": "Transaction type",
    "order_status": "Purchase order status",
    "movement_type": "Inventory movement",
    "product_type": "Product category",
    "sla_status": "Delivery status"
}

def get_binding(visual):

    for role in visual.get(
        "query", {}
    ).get("queryState", {}).values():

        for projection in role.get("projections", []):

            column = projection.get(
                "field", {}
            ).get("Column")

            if column:

                return {
                    "table": column[
                        "Expression"
                    ]["SourceRef"]["Entity"],
                    "column": column["Property"]
                }

    raise ValueError("Slicer column binding not found")

def validate_layout(page_name, visuals, width, height):

    for definition in visuals:

        p = definition["position"]

        if (
            p["x"] < 0
            or p["y"] < 0
            or p["width"] <= 0
            or p["height"] <= 0
            or p["x"] + p["width"] > width + 0.01
            or p["y"] + p["height"] > height + 0.01
        ):
            raise ValueError(
                f"Invalid boundary: {page_name}"
            )

    for first, second in combinations(visuals, 2):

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

print("NEXUSDW PREMIUM V2 FILTER ENGINE")
print("=" * 80)
print(f"Backup: {backup}")

slicer_count = 0
resized_charts = 0
filtered_pages = 0
total_visuals = 0

details = []
pending_writes = []

for page_path in sorted(PAGES.glob("*/page.json")):

    page = read_json(page_path)
    page_name = page["displayName"]

    accent = tokens["pages"][page_name]["accent"]

    definitions = [
        (path, read_json(path))
        for path in sorted(
            (page_path.parent / "visuals")
            .glob("*/visual.json")
        )
    ]

    total_visuals += len(definitions)

    slicers = [
        (path, definition)
        for path, definition in definitions
        if definition["visual"]["visualType"] == "slicer"
    ]

    if not slicers:
        continue

    filtered_pages += 1

    for path, definition in slicers:

        visual = definition["visual"]

        original_query = copy.deepcopy(
            visual.get("query")
        )

        binding = get_binding(visual)

        column = binding["column"]

        label = friendly_names.get(
            column,
            column.replace("_", " ").capitalize()
        )

        objects = visual.setdefault("objects", {})

        container = visual.setdefault(
            "visualContainerObjects", {}
        )

        # Configure native dropdown mode.

        set_properties(
            objects,
            "data",
            {"mode": string("Dropdown")}
        )

        # Preserve multi-select behavior.

        set_properties(
            objects,
            "selection",
            {"singleSelect": boolean(False)}
        )

        # Remove redundant slicer header.
        # The container title supplies the friendly label.

        set_properties(
            objects,
            "header",
            {
                "show": boolean(False),
                "fontColor": color(C["text_secondary"]),
                "textSize": number(12)
            }
        )

        set_properties(
            objects,
            "items",
            {
                "fontColor": color(C["text_primary"]),
                "textSize": number(12),
                "background": color(C["visual"])
            }
        )

        set_properties(
            container,
            "title",
            {
                "show": boolean(True),
                "text": string(label),
                "fontColor": color(C["text_secondary"]),
                "fontSize": number(12),
                "fontFamily": string("Segoe UI Semibold")
            }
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
                "radius": number(8)
            }
        )

        definition["position"]["height"] = 72

        assert visual.get("query") == original_query

        slicer_count += 1

        details.append({
            "page": page_name,
            "visual_id": definition["name"],
            "label": label,
            "table": binding["table"],
            "column": column,
            "accent": accent,
            "mode": "Dropdown",
            "height": 72,
            "original_binding_preserved": True
        })

        print(
            f"{page_name:<33} "
            f"{label:<24} DROPDOWN"
        )

    # Reclaim the freed vertical space for charts.

    charts = [
        (path, definition)
        for path, definition in definitions
        if definition["visual"]["visualType"]
        not in {
            "card",
            "cardVisual",
            "slicer",
            "textbox"
        }
    ]

    charts.sort(
        key=lambda item: (
            item[1]["position"]["y"],
            item[1]["position"]["x"]
        )
    )

    assert len(charts) == 4

    chart_top = 348
    chart_bottom = 846
    gap = 16

    chart_height = (
        chart_bottom - chart_top - gap
    ) / 2

    for i, (path, definition) in enumerate(charts):

        p = definition["position"]

        p["y"] = chart_top + (
            i // 2
        ) * (chart_height + gap)

        p["height"] = chart_height

        resized_charts += 1

    validate_layout(
        page_name,
        [
            definition
            for path, definition in definitions
        ],
        page["width"],
        page["height"]
    )

    pending_writes.extend(definitions)

assert slicer_count == 9
assert total_visuals == 122

# Commit only after all affected pages pass validation.

for path, definition in pending_writes:
    write_json(path, definition)

summary = {
    "design_version": "2.0.0",
    "slicers_configured": slicer_count,
    "dropdown_mode_configured": slicer_count,
    "affected_pages": filtered_pages,
    "analytical_charts_resized": resized_charts,
    "total_visuals_preserved": total_visuals,
    "filter_height_before": 100,
    "filter_height_after": 72,
    "space_reclaimed_px": 28,
    "visual_overlaps": 0,
    "original_filter_bindings_preserved": True,
    "unknown_values_removed": False,
    "desktop_interaction_verified": False,
    "backup": str(backup),
    "details": details
}

write_json(
    DESIGN / "premium_slicer_summary.json",
    summary
)

print("=" * 80)
print(f"Slicers configured: {slicer_count}")
print(f"Dropdown modes configured: {slicer_count}")
print(f"Affected report pages: {filtered_pages}")
print(f"Analytical charts resized: {resized_charts}")
print(f"Total visuals preserved: {total_visuals}")
print("Filter height: 100 px -> 72 px")
print("Vertical space reclaimed per page: 28 px")
print("Visual overlaps: 0")
print("Original filter bindings: PRESERVED")
print("Premium filter redesign completed.")
print("Desktop interaction verification pending.")
