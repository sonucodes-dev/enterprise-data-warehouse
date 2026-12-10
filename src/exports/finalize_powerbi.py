from pathlib import Path
from itertools import combinations
from datetime import datetime, timezone
import json
import os

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "reports/powerbi"
PROJECT = BASE / "NexusDW"
PAGES = PROJECT / "NexusDW.Report/definition/pages"

print("NEXUSDW POWER BI FINAL VALIDATION")
print("=" * 75)

page_count = 0
visual_count = 0
overlaps = []

for page_path in sorted(PAGES.glob("*/page.json")):

    page = json.loads(
        page_path.read_text(encoding="utf-8-sig")
    )

    visuals = [
        json.loads(path.read_text(encoding="utf-8-sig"))
        for path in sorted(
            (page_path.parent / "visuals").glob("*/visual.json")
        )
    ]

    for visual in visuals:

        p = visual["position"]

        if (
            p["x"] < 0
            or p["y"] < 0
            or p["width"] <= 0
            or p["height"] <= 0
            or p["x"] + p["width"] > page["width"]
            or p["y"] + p["height"] > page["height"]
        ):
            raise ValueError(
                f"Invalid visual boundary: {page['displayName']}"
            )

    for first, second in combinations(visuals, 2):

        a = first["position"]
        b = second["position"]

        if (
            a["x"] < b["x"] + b["width"]
            and a["x"] + a["width"] > b["x"]
            and a["y"] < b["y"] + b["height"]
            and a["y"] + a["height"] > b["y"]
        ):
            overlaps.append({
                "page": page["displayName"],
                "first": first["name"],
                "second": second["name"]
            })

    page_count += 1
    visual_count += len(visuals)

    print(
        f"{page['displayName']:<35} "
        f"{len(visuals):>3} visuals"
    )

assert page_count == 7
assert visual_count == 73

if overlaps:
    raise ValueError(
        f"Overlapping visuals detected: {overlaps}"
    )

print("-" * 75)
print("PASS: All visual boundaries")
print("PASS: No overlapping visuals")

# Protect generated and local-only data.

ignore_path = ROOT / ".gitignore"

content = ignore_path.read_text(
    encoding="utf-8-sig"
)

rules = [
    "reports/powerbi/semantic_model/data/",
    "reports/powerbi/data/",
    "reports/advanced_analytics/",
    "**/.pbi/",
    "*.pbix",
    "*.pbit",
    "apps/web/public/data/",
    "dbt/target/",
    "dbt/logs/",
    "dbt/dbt_packages/",
    "node_modules/",
    "dist/",
    ".wrangler/",
    ".env",
    ".env.*",
    "!.env.example"
]

existing = set(content.splitlines())

missing = [
    rule for rule in rules
    if rule not in existing
]

if missing:

    content = (
        content.rstrip()
        + "\n\n# Generated data and local application caches\n"
        + "\n".join(missing)
        + "\n"
    )

    ignore_path.write_text(
        content,
        encoding="utf-8"
    )

print("PASS: Git exclusion rules configured")

# Record previously observed and current validation.

summary = {
    "project": "NexusDW",
    "validated_at_utc": datetime.now(
        timezone.utc
    ).isoformat(),
    "report_pages": page_count,
    "visual_definitions": visual_count,
    "semantic_model_tables": 16,
    "dax_measures": 47,
    "relationships": 25,
    "previous_schema_checks_passed": 86,
    "previous_field_bindings_validated": 105,
    "visual_overlaps": len(overlaps),
    "canvas_validation": "PASSED",
    "initial_desktop_rendering": "USER_VERIFIED",
    "post_polish_rendering": "PENDING",
    "public_powerbi_deployment": False,
    "status": "STATIC_VALIDATION_PASSED"
}

(BASE / "powerbi_final_validation.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 75)
print(f"Report pages: {page_count}")
print(f"Visual definitions: {visual_count}")
print(f"Visual overlaps: {len(overlaps)}")
print("Git exclusions: CONFIGURED")
print("Power BI static validation: PASSED")

entry = PROJECT / "NexusDW.pbip"

os.startfile(str(entry))

print("Power BI project launch requested.")
print("Final visual verification pending.")
