from pathlib import Path
import json
import re
import os

from src.exports.generate_powerbi_visuals import (
    build_model_index,
    validate_fields
)

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "reports/powerbi"
PROJECT = BASE / "NexusDW"

MODEL = PROJECT / "NexusDW.SemanticModel/definition"
REPORT = PROJECT / "NexusDW.Report/definition"
ENTRY = PROJECT / "NexusDW.pbip"

print("NEXUSDW POWER BI PREFLIGHT VALIDATION")
print("=" * 80)

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

require(ENTRY.is_file(), "PBIP entry point missing")

quality = json.loads(
    (BASE / "powerbi_schema_validation.json")
    .read_text(encoding="utf-8")
)

require(
    quality["schema_files_failed"] == 0,
    "Microsoft schema failures detected"
)

require(
    quality["schema_files_unavailable"] == 0,
    "Microsoft schema validation incomplete"
)

print("PASS: Microsoft schema validation")

index = build_model_index()

model_tables = len(index)

measure_count = sum(
    len(table["Measure"])
    for table in index.values()
)

require(model_tables == 16, "Unexpected table count")
require(measure_count == 47, "Unexpected measure count")

print(f"PASS: Semantic model tables: {model_tables}")
print(f"PASS: DAX measure definitions: {measure_count}")

# Check imported CSV dependencies.

source_files = []

for path in sorted((MODEL / "tables").glob("*.tmdl")):

    content = path.read_text(encoding="utf-8")

    sources = re.findall(
        r'File\.Contents\("([^"]+)"\)',
        content
    )

    require(
        len(sources) == 1,
        f"Unexpected partition source: {path.name}"
    )

    source = Path(sources[0])

    require(
        source.is_file(),
        f"Missing source file: {source}"
    )

    require(
        source.stat().st_size > 0,
        f"Empty source file: {source}"
    )

    source_files.append(source)

    print(
        f"PASS: {path.stem:<30} "
        f"{source.stat().st_size / 1024 / 1024:>8.2f} MB"
    )

require(
    len(source_files) == 16,
    "Unexpected source file count"
)

# Validate relationship endpoints.

relationships = (
    MODEL / "relationships.tmdl"
).read_text(encoding="utf-8")

relationship_count = len(
    re.findall(r"(?m)^relationship ", relationships)
)

require(
    relationship_count == 25,
    "Unexpected relationship count"
)

endpoints = re.findall(
    r"(?m)^\s*(?:fromColumn|toColumn):\s*"
    r"(\w+)\.(\w+)\s*$",
    relationships
)

require(
    len(endpoints) == 50,
    "Unexpected relationship endpoint count"
)

for table, column in endpoints:

    require(
        table in index,
        f"Unknown relationship table: {table}"
    )

    require(
        column in index[table]["Column"],
        f"Unknown relationship column: {table}.{column}"
    )

print("PASS: All 25 relationship definitions")
print("PASS: All 50 relationship endpoints")

# Validate report definitions and field bindings.

pages = list(
    (REPORT / "pages").glob("*/page.json")
)

visuals = list(
    (REPORT / "pages").glob("*/visuals/*/visual.json")
)

require(len(pages) == 7, "Unexpected page count")
require(len(visuals) == 73, "Unexpected visual count")

bindings = 0

for path in visuals:

    definition = json.loads(
        path.read_text(encoding="utf-8")
    )

    bindings += validate_fields(
        definition, index
    )

require(bindings == 105, "Unexpected field binding count")

print(f"PASS: Report pages: {len(pages)}")
print(f"PASS: Report visuals: {len(visuals)}")
print(f"PASS: Visual field bindings: {bindings}")

# Verify report-to-model connection.

connection = json.loads(
    (PROJECT / "NexusDW.Report/definition.pbir")
    .read_text(encoding="utf-8")
)

relative_path = connection[
    "datasetReference"
]["byPath"]["path"]

target = (
    PROJECT / "NexusDW.Report" / relative_path
).resolve()

require(
    (target / "definition.pbism").is_file(),
    "Report semantic model connection invalid"
)

print("PASS: Report-to-model connection")

summary = {
    "project": "NexusDW",
    "model_tables": model_tables,
    "measure_definitions": measure_count,
    "relationships": relationship_count,
    "relationship_endpoints": len(endpoints),
    "source_files": len(source_files),
    "source_size_bytes": sum(
        path.stat().st_size for path in source_files
    ),
    "report_pages": len(pages),
    "visuals": len(visuals),
    "field_bindings": bindings,
    "schema_validation": "PASSED",
    "preflight_status": "PASSED",
    "desktop_runtime_verified": False,
    "data_refresh_verified": False
}

(BASE / "powerbi_preflight.json").write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print("=" * 80)
print("PREFLIGHT VALIDATION: ALL PASSED")
print(
    "Total source data: "
    f"{summary['source_size_bytes'] / 1024 / 1024:.2f} MB"
)
print(f"Project: {ENTRY}")
print()
print("Launching Power BI Desktop...")

try:
    os.startfile(str(ENTRY))
    print("Project launch requested successfully.")
except OSError as error:
    print(f"Automatic launch unavailable: {error}")
    print(f"Open this project file directly: {ENTRY}")

print("Power BI runtime verification remains pending.")
