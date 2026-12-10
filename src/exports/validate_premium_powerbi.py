from pathlib import Path
from collections import Counter
from itertools import combinations
from datetime import datetime, timezone
from urllib.parse import urlparse
import hashlib
import json
import re

import requests
from referencing import Registry, Resource
from jsonschema.validators import validator_for

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"
DESIGN = BASE / "design_system"
PROJECT = BASE / "NexusDW"
REPORT = PROJECT / "NexusDW.Report"
MODEL = PROJECT / "NexusDW.SemanticModel"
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
design_validation = read_json(
    DESIGN / "design_validation.json"
)

original = Path(
    design_validation["backup_path"]
)

errors = []
warnings = []
counts = Counter()

def check(condition, message):

    if not condition:
        errors.append(message)

def digest(path):
    return hashlib.sha256(
        path.read_bytes()
    ).hexdigest()

print("NEXUSDW PREMIUM V2 QUALITY GATE")
print("=" * 80)

# --------------------------------------------------
# 1. Validate design configuration.
# --------------------------------------------------

check(
    len(tokens["colors"]) == 21,
    "Unexpected design color count"
)

check(
    len(tokens["pages"]) == 7,
    "Unexpected page design count"
)

check(
    len(tokens["measure_colors"]) == 47,
    "Unexpected measure color count"
)

check(
    design_validation["contrast_checks_passed"] == 9,
    "Design contrast validation incomplete"
)

print("DESIGN SYSTEM: CHECKED")

# --------------------------------------------------
# 2. Validate report structure and geometry.
# --------------------------------------------------

current_bindings = {}
original_bindings = {}
page_details = []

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

for page_path in sorted(PAGES.glob("*/page.json")):

    page = read_json(page_path)
    page_name = page["displayName"]

    counts["pages"] += 1

    definitions = [
        read_json(path)
        for path in sorted(
            (page_path.parent / "visuals")
            .glob("*/visual.json")
        )
    ]

    page_types = Counter()

    for definition in definitions:

        visual = definition["visual"]
        kind = visual["visualType"]
        name = definition["name"]

        counts["visuals"] += 1
        page_types[kind] += 1

        if kind in {"card", "cardVisual"}:
            counts["cards"] += 1

        elif kind in chart_types:
            counts["charts"] += 1

            if visual.get(
                "objects", {}
            ).get("dataPoint"):
                counts["colored_charts"] += 1

            if visual.get(
                "query", {}
            ).get("sortDefinition"):
                counts["sorted_charts"] += 1

        elif kind == "slicer":

            counts["slicers"] += 1

            mode = (
                visual.get("objects", {})
                .get("data", [{}])[0]
                .get("properties", {})
                .get("mode", {})
                .get("expr", {})
                .get("Literal", {})
                .get("Value", "")
            )

            check(
                mode == "'Dropdown'",
                f"Slicer mode mismatch: {name}"
            )

        elif kind == "tableEx":
            counts["tables"] += 1

        elif kind == "textbox":
            counts["textboxes"] += 1

        else:
            warnings.append(
                f"Unexpected visual type: {kind}"
            )

        if kind != "textbox":

            current_bindings[name] = (
                visual.get("query", {})
                .get("queryState", {})
            )

        # Canvas boundaries.

        p = definition["position"]

        valid = (
            p["x"] >= 0
            and p["y"] >= 0
            and p["width"] > 0
            and p["height"] > 0
            and p["x"] + p["width"]
                <= page["width"] + 0.01
            and p["y"] + p["height"]
                <= page["height"] + 0.01
        )

        check(
            valid,
            f"Invalid boundary: {page_name}/{name}"
        )

        counts["boundary_checks"] += 1

    # Visual overlap detection.

    for first, second in combinations(definitions, 2):

        a = first["position"]
        b = second["position"]

        overlap = (
            a["x"] < b["x"] + b["width"] - 0.01
            and a["x"] + a["width"] > b["x"] + 0.01
            and a["y"] < b["y"] + b["height"] - 0.01
            and a["y"] + a["height"] > b["y"] + 0.01
        )

        counts["overlap_comparisons"] += 1

        if overlap:

            counts["overlaps"] += 1

            errors.append(
                f"Overlap: {page_name}/"
                f"{first['name']}/{second['name']}"
            )

    page_details.append({
        "page": page_name,
        "visuals": len(definitions),
        "types": dict(page_types)
    })

    print(
        f"{page_name:<35} "
        f"{len(definitions):>3} visuals checked"
    )

expected = {
    "pages": 7,
    "visuals": 122,
    "cards": 36,
    "charts": 27,
    "slicers": 9,
    "tables": 1,
    "textboxes": 49,
    "colored_charts": 27,
    "sorted_charts": 22,
    "overlaps": 0
}

for key, value in expected.items():

    check(
        counts[key] == value,
        f"{key}: expected {value}, "
        f"found {counts[key]}"
    )

# --------------------------------------------------
# 3. Regression checks against original project.
# --------------------------------------------------

original_pages = (
    original
    / "NexusDW.Report/definition/pages"
)

for path in original_pages.glob(
    "*/visuals/*/visual.json"
):

    definition = read_json(path)
    visual = definition["visual"]

    if visual["visualType"] == "textbox":
        continue

    original_bindings[definition["name"]] = (
        visual.get("query", {})
        .get("queryState", {})
    )

check(
    len(original_bindings) == 73,
    "Original analytical visual count mismatch"
)

check(
    original_bindings.keys()
    == current_bindings.keys(),
    "Analytical visual identities changed"
)

for name, binding in original_bindings.items():

    check(
        current_bindings.get(name) == binding,
        f"Original field binding changed: {name}"
    )

    if current_bindings.get(name) == binding:
        counts["bindings_preserved"] += 1

original_model = (
    original / "NexusDW.SemanticModel"
)

original_tmdl = {
    str(path.relative_to(original_model)): digest(path)
    for path in original_model.rglob("*.tmdl")
}

current_tmdl = {
    str(path.relative_to(MODEL)): digest(path)
    for path in MODEL.rglob("*.tmdl")
}

check(
    bool(original_tmdl),
    "Original TMDL backup missing"
)

check(
    original_tmdl == current_tmdl,
    "Semantic model TMDL changed during redesign"
)

counts["unchanged_tmdl_files"] = sum(
    current_tmdl.get(name) == checksum
    for name, checksum in original_tmdl.items()
)

table_files = list(
    (MODEL / "definition/tables").glob("*.tmdl")
)

counts["model_tables"] = len(table_files)

counts["measures"] = sum(
    len(re.findall(
        r"(?m)^\s*measure\s+",
        path.read_text(encoding="utf-8-sig")
    ))
    for path in table_files
)


expected_business_tables = {
    "dim_carrier",
    "dim_country",
    "dim_customer",
    "dim_date",
    "dim_finance_account",
    "dim_product",
    "dim_supplier",
    "dim_warehouse",
    "engineering_benchmarks",
    "engineering_quality",
    "fact_finance",
    "fact_inventory_movements",
    "fact_opening_inventory",
    "fact_procurement",
    "fact_retail_sales",
    "fact_shipments"
}

business_names = {
    path.stem
    for path in table_files
    if path.stem in expected_business_tables
}

generated_names = {
    path.stem
    for path in table_files
    if (
        path.stem.startswith("LocalDateTable_")
        or path.stem.startswith("DateTableTemplate_")
    )
    and re.search(
        r"(?m)^\s*isHidden\s*$",
        path.read_text(encoding="utf-8-sig")
    )
}

counts["business_tables"] = len(business_names)
counts["automatic_date_tables"] = len(generated_names)

check(
    business_names == expected_business_tables,
    "Business table inventory changed"
)

check(
    len(business_names) + len(generated_names)
    == len(table_files),
    "Unexpected semantic model tables detected"
)

print(
    f"Business tables: {len(business_names)}"
)

print(
    f"Automatic hidden date tables: {len(generated_names)}"
)

check(counts["measures"] == 47, "Measure count changed")

print("-" * 80)
print(
    "Original analytical bindings preserved: "
    f"{counts['bindings_preserved']}/73"
)

print(
    "Unchanged TMDL files: "
    f"{counts['unchanged_tmdl_files']}"
)

# --------------------------------------------------
# 4. Validate theme resources.
# --------------------------------------------------

report = read_json(
    REPORT / "definition/report.json"
)

theme_name = report[
    "themeCollection"
]["customTheme"]["name"]

check(
    theme_name == "NexusDW-Premium-V2.json",
    "Premium theme is not active"
)

theme_path = (
    REPORT / "StaticResources/RegisteredResources"
    / theme_name
)

check(
    theme_path.is_file(),
    "Registered premium theme file missing"
)

if theme_path.is_file():

    check(
        read_json(theme_path)
        == read_json(DESIGN / theme_name),
        "Premium theme differs from source design"
    )

resource_matches = [
    item
    for package in report.get("resourcePackages", [])
    for item in package.get("items", [])
    if item.get("name") == theme_name
]

check(
    len(resource_matches) == 1,
    "Premium theme resource registration mismatch"
)

print("Premium theme registration: CHECKED")

# --------------------------------------------------
# 5. Validate declared Microsoft JSON schemas.
# --------------------------------------------------

session = requests.Session()
schema_cache = {}

allowed_hosts = {
    "developer.microsoft.com",
    "json-schema.org",
    "www.json-schema.org",
    "raw.githubusercontent.com"
}

def retrieve_schema(uri):

    if uri not in schema_cache:

        host = urlparse(uri).hostname

        if host not in allowed_hosts:
            raise ValueError(
                f"Schema host not allowed: {host}"
            )

        response = session.get(
            uri,
            timeout=30
        )

        if (
            response.status_code == 404
            and uri.startswith(
                "https://developer.microsoft.com/json-schemas/"
            )
        ):

            relative = uri.split("/json-schemas/", 1)[1]

            mirror = (
                "https://raw.githubusercontent.com/"
                "microsoft/json-schemas/main/"
                + relative
            )

            response = session.get(
                mirror,
                timeout=30
            )

        response.raise_for_status()

        schema_cache[uri] = response.json()

    return schema_cache[uri]

def retrieve_resource(uri):

    schema = retrieve_schema(uri)

    return Resource.from_contents(schema)

registry = Registry(
    retrieve=retrieve_resource
)

schema_details = []

print()
print("MICROSOFT JSON SCHEMA VALIDATION")
print("=" * 80)

files = sorted(
    path
    for path in PROJECT.rglob("*")
    if path.is_file()
    and path.suffix.lower() in {
        ".json", ".pbip", ".pbir", ".pbism"
    }
    and ".pbi" not in path.parts
)

for path in files:

    relative = str(
        path.relative_to(PROJECT)
    )

    data = read_json(path)

    schema_url = data.get("$schema")

    if not schema_url:

        counts["no_declared_schema"] += 1

        schema_details.append({
            "file": relative,
            "status": "NO_DECLARED_SCHEMA"
        })

        continue

    try:

        schema = retrieve_schema(schema_url)

        validator_class = validator_for(schema)

        validator = validator_class(
            schema,
            registry=registry
        )

        failures = list(
            validator.iter_errors(data)
        )

        if failures:

            counts["schema_failed"] += 1

            print(f"FAILED: {relative}")

            messages = []

            for failure in failures[:10]:

                message = (
                    f"{failure.json_path}: "
                    f"{failure.message}"
                )

                messages.append(message)

                print(f"  {message}")

            errors.append(
                f"Schema validation failed: {relative}"
            )

            schema_details.append({
                "file": relative,
                "status": "FAILED",
                "errors": messages
            })

        else:

            counts["schema_passed"] += 1

            schema_details.append({
                "file": relative,
                "status": "PASSED"
            })

    except Exception as error:

        counts["schema_unavailable"] += 1

        print(f"UNAVAILABLE: {relative}")
        print(f"  {error}")

        errors.append(
            f"Schema unavailable: {relative}"
        )

        schema_details.append({
            "file": relative,
            "status": "UNAVAILABLE",
            "error": str(error)
        })

# --------------------------------------------------
# 6. Record final quality-gate results.
# --------------------------------------------------

status = (
    "PASSED"
    if not errors
    else "REVIEW_REQUIRED"
)

summary = {
    "project": "NexusDW",
    "design_version": "2.0.0",
    "validated_at_utc": datetime.now(
        timezone.utc
    ).isoformat(),
    "status": status,
    "counts": dict(counts),
    "schemas_downloaded": len(schema_cache),
    "errors": errors,
    "warnings": warnings,
    "pages": page_details,
    "schema_details": schema_details,
    "desktop_runtime_verified": False,
    "slicer_interactions_verified": False
}

write_json(
    DESIGN / "premium_final_validation.json",
    summary
)

print("=" * 80)
print("PREMIUM V2 VALIDATION SUMMARY")
print("=" * 80)

for key, label in [
    ("pages", "Report pages"),
    ("visuals", "Total visual elements"),
    ("cards", "Premium KPI cards"),
    ("charts", "Business charts"),
    ("slicers", "Dropdown slicers"),
    ("tables", "Engineering tables"),
    ("textboxes", "Branded text elements"),
    ("colored_charts", "Semantic colored charts"),
    ("sorted_charts", "Explicitly sorted charts"),
    ("bindings_preserved", "Preserved analytical bindings"),
    ("model_tables", "Semantic model tables"),
    ("measures", "DAX measures"),
    ("boundary_checks", "Canvas boundary checks"),
    ("overlap_comparisons", "Pairwise overlap comparisons"),
    ("overlaps", "Visual overlaps"),
    ("schema_passed", "Microsoft schemas passed"),
    ("schema_failed", "Microsoft schemas failed"),
    ("schema_unavailable", "Unavailable schemas"),
    ("no_declared_schema", "Files without declared schema")
]:

    print(f"{label:<40} {counts[key]}")

print("-" * 80)
print(f"Schemas downloaded: {len(schema_cache)}")
print(f"Errors: {len(errors)}")
print(f"Warnings: {len(warnings)}")

for error in errors:
    print(f"ERROR: {error}")

for warning in warnings:
    print(f"WARNING: {warning}")

print("=" * 80)
print(f"QUALITY GATE: {status}")
print("Desktop rendering verification remains pending.")
print(
    "Validation report: "
    "reports/powerbi/design_system/"
    "premium_final_validation.json"
)

if errors:
    raise SystemExit(1)
