from pathlib import Path
from datetime import datetime
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"
REPORT = BASE / "NexusDW/NexusDW.Report"
PAGES = REPORT / "definition/pages"

BACKUP = ROOT / "data/processed/powerbi_backups" / (
    datetime.now().strftime("%Y%m%d_%H%M%S")
)

shutil.copytree(REPORT, BACKUP)

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write_json(path, data):
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

def literal(value):
    return {"expr": {"Literal": {"Value": value}}}

def color(value):
    return {
        "solid": {
            "color": literal("'" + value + "'")
        }
    }

def set_property(objects, name, prop, value):

    entries = objects.setdefault(name, [])

    if not entries:
        entries.append({"properties": {}})

    for entry in entries:
        entry.setdefault("properties", {})[prop] = value

charts = 0
cards = 0
slicers = 0
tables = 0

print("NEXUSDW POWER BI PRESENTATION POLISH")
print("=" * 75)
print(f"Backup created: {BACKUP}")

for page_path in sorted(PAGES.glob("*/page.json")):

    page = read_json(page_path)

    visual_paths = sorted(
        (page_path.parent / "visuals").glob("*/visual.json")
    )

    visuals = [
        (path, read_json(path))
        for path in visual_paths
    ]

    has_slicers = any(
        data["visual"]["visualType"] == "slicer"
        for path, data in visuals
    )

    for path, data in visuals:

        visual = data["visual"]
        kind = visual["visualType"]
        position = data["position"]

        objects = visual.setdefault("objects", {})

        container = visual.setdefault(
            "visualContainerObjects", {}
        )

        set_property(
            container, "title", "fontColor",
            color("#F1F5F9")
        )

        set_property(
            container, "title", "fontSize",
            literal("14D")
        )

        if kind in {
            "lineChart",
            "clusteredBarChart",
            "clusteredColumnChart",
            "donutChart"
        }:

            for axis in ["categoryAxis", "valueAxis"]:

                set_property(
                    objects, axis, "labelColor",
                    color("#CBD5E1")
                )

                set_property(
                    objects, axis, "fontSize",
                    literal("11D")
                )

                set_property(
                    objects, axis, "showAxisTitle",
                    literal("false")
                )

            set_property(
                objects, "legend", "labelColor",
                color("#E2E8F0")
            )

            set_property(
                objects, "legend", "fontSize",
                literal("11D")
            )

            set_property(
                objects, "labels", "color",
                color("#CBD5E1")
            )

            charts += 1

        elif kind in {"card", "cardVisual"}:

            cards += 1

        elif kind == "slicer":

            position["height"] = 100

            set_property(
                objects, "items", "fontColor",
                color("#F1F5F9")
            )

            set_property(
                objects, "items", "textSize",
                literal("12D")
            )

            slicers += 1

        elif kind == "tableEx":

            tables += 1

        # Create extra space for slicer controls.

        if has_slicers and position["y"] >= 260:

            if position["y"] < 580:
                position["y"] += 40
                position["height"] -= 20
            else:
                position["y"] += 20
                position["height"] -= 20

        if position["y"] + position["height"] > page["height"]:
            raise ValueError("Visual exceeds page height")

        write_json(path, data)

    print(f"Updated: {page['displayName']}")

summary = {
    "pages_updated": 7,
    "charts_updated": charts,
    "cards_reviewed": cards,
    "slicers_updated": slicers,
    "tables_reviewed": tables,
    "backup_path": str(BACKUP),
    "desktop_verification_pending": True
}

write_json(
    BASE / "presentation_polish_summary.json",
    summary
)

print("=" * 75)
print(f"Charts updated: {charts}")
print(f"Cards reviewed: {cards}")
print(f"Slicers updated: {slicers}")
print(f"Tables reviewed: {tables}")
print("Presentation polish generated successfully.")
print("Power BI visual verification required.")
