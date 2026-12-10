from pathlib import Path
from datetime import datetime
import json
import re
import shutil
import requests

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"
DESIGN = BASE / "design_system"
PROJECT = BASE / "NexusDW"

MODEL = PROJECT / "NexusDW.SemanticModel"
TABLES = MODEL / "definition/tables"

VALIDATOR = (
    ROOT / "src/exports/validate_premium_powerbi.py"
)

print("NEXUSDW PREMIUM VALIDATION COMPATIBILITY")
print("=" * 80)

# --------------------------------------------------
# 1. Inspect actual semantic model tables.
# --------------------------------------------------

business_tables = []
automatic_tables = []
unexpected_tables = []

expected_tables = {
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

for path in sorted(TABLES.glob("*.tmdl")):

    name = path.stem

    content = path.read_text(
        encoding="utf-8-sig"
    )

    if name in expected_tables:

        business_tables.append(name)
        kind = "BUSINESS TABLE"

    elif (
        name.startswith("LocalDateTable_")
        or name.startswith("DateTableTemplate_")
    ) and re.search(
        r"(?m)^\s*isHidden\s*$",
        content
    ):

        automatic_tables.append(name)
        kind = "HIDDEN DATE TABLE"

    else:

        unexpected_tables.append(name)
        kind = "REVIEW REQUIRED"

    print(f"{kind:<22} {name}")

missing_tables = sorted(
    expected_tables - set(business_tables)
)

print("-" * 80)
print(f"Business tables: {len(business_tables)}")
print(f"Hidden date tables: {len(automatic_tables)}")
print(f"Unexpected tables: {len(unexpected_tables)}")
print(f"Missing business tables: {len(missing_tables)}")

if unexpected_tables or missing_tables:

    raise ValueError(
        "Unexpected semantic model structure. "
        "Review the table inventory above."
    )

assert len(business_tables) == 16

print("PASS: Business table inventory")

# --------------------------------------------------
# 2. Check exact schema versions.
# --------------------------------------------------

schema_urls = [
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
]

session = requests.Session()
schema_results = []

print()
print("MICROSOFT SCHEMA AVAILABILITY")
print("=" * 80)

for url in schema_urls:

    relative = url.split("/json-schemas/", 1)[1]

    mirror = (
        "https://raw.githubusercontent.com/"
        "microsoft/json-schemas/main/" + relative
    )

    result = {
        "declared_schema": url,
        "official_mirror": mirror,
        "available": False,
        "attempts": []
    }

    for source in [url, mirror]:

        try:

            response = session.get(
                source,
                timeout=30
            )

            result["attempts"].append({
                "url": source,
                "http_status": response.status_code
            })

            print(
                f"HTTP {response.status_code}: {source}"
            )

            if response.status_code == 200:

                schema = response.json()

                if isinstance(schema, dict) and (
                    "$schema" in schema
                    or "$id" in schema
                    or "properties" in schema
                ):

                    result["available"] = True
                    result["resolved_url"] = source

                    break

        except Exception as error:

            result["attempts"].append({
                "url": source,
                "error": str(error)
            })

            print(f"Unavailable: {error}")

    schema_results.append(result)

# --------------------------------------------------
# 3. Improve validator table classification.
# --------------------------------------------------

backup = (
    ROOT / "data/processed/powerbi_backups"
    / ("validator_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(
    VALIDATOR,
    backup / VALIDATOR.name
)

content = VALIDATOR.read_text(
    encoding="utf-8-sig"
)

old_table_check = (
    'check(counts["model_tables"] == 16, '
    '"Table count changed")'
)

new_table_check = '''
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
        r"(?m)^\\\\s*isHidden\\\\s*$",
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
'''

if old_table_check in content:

    content = content.replace(
        old_table_check,
        new_table_check,
        1
    )

# --------------------------------------------------
# 4. Add official schema mirror fallback.
# --------------------------------------------------

old_retrieval = '''        response.raise_for_status()

        schema_cache[uri] = response.json()'''

new_retrieval = '''        if (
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

        schema_cache[uri] = response.json()'''

if old_retrieval in content:

    content = content.replace(
        old_retrieval,
        new_retrieval,
        1
    )

compile(
    content,
    str(VALIDATOR),
    "exec"
)

VALIDATOR.write_text(
    content,
    encoding="utf-8"
)

print("PASS: Validator compatibility updated")

# --------------------------------------------------
# 5. Record compatibility audit.
# --------------------------------------------------

summary = {
    "business_tables": business_tables,
    "automatic_date_tables": automatic_tables,
    "unexpected_tables": unexpected_tables,
    "missing_business_tables": missing_tables,
    "schema_availability": schema_results,
    "exact_schema_versions_available": sum(
        item["available"]
        for item in schema_results
    ),
    "semantic_model_modified": False,
    "report_definitions_modified": False,
    "validator_backup": str(backup)
}

output = DESIGN / "compatibility_audit.json"

output.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 80)
print(f"Business tables: {len(business_tables)}")
print(f"Automatic date tables: {len(automatic_tables)}")
print(f"Total model tables: {len(list(TABLES.glob('*.tmdl')))}")
print(f"Exact missing schemas recovered: {summary['exact_schema_versions_available']}/2")
print("Semantic model: UNCHANGED")
print("Report definitions: UNCHANGED")
print("Validator compatibility audit completed.")
