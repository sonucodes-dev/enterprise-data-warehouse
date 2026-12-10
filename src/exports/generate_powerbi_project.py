from pathlib import Path
import json
import re
import hashlib

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "reports/powerbi/semantic_model"
PROJECT = ROOT / "reports/powerbi/NexusDW"

MODEL = PROJECT / "NexusDW.SemanticModel"
REPORT = PROJECT / "NexusDW.Report"

DEFINITION = MODEL / "definition"
TABLES = DEFINITION / "tables"

REPORT_DEF = REPORT / "definition"
PAGES = REPORT_DEF / "pages"

for directory in [TABLES, PAGES]:
    directory.mkdir(parents=True, exist_ok=True)

SCHEMA = "https://developer.microsoft.com/json-schemas/fabric"

def write_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(content, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

def write_text(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")

manifest = json.loads(
    (BASE / "semantic_model_manifest.json").read_text(
        encoding="utf-8"
    )
)

source = (
    BASE / "tmdl/nexusdw_model.tmdl"
).read_text(encoding="utf-8")

# Separate table and relationship definitions.

blocks = re.split(
    r"(?m)^\t(?=table |relationship )",
    source
)

table_names = []
relationship_blocks = []

for block in blocks:

    if not block.startswith(("table ", "relationship ")):
        continue

    lines = block.rstrip().splitlines()

    normalized = "\n".join(
        [lines[0]] + [
            line[1:] if line.startswith("\t") else line
            for line in lines[1:]
        ]
    ) + "\n"

    if block.startswith("table "):

        name = lines[0].split(" ", 1)[1].strip()

        write_text(
            TABLES / f"{name}.tmdl",
            normalized
        )

        table_names.append(name)

        print(f"Table generated: {name}")

    else:
        relationship_blocks.append(normalized)

assert len(table_names) == 14
assert len(relationship_blocks) == 25

# Database definition.

write_text(
    DEFINITION / "database.tmdl",
    "database\n"
    "\tcompatibilityLevel: 1600\n"
)

# Model definition and table references.

model_lines = [
    "model Model",
    "\tculture: en-GB",
    "\tdefaultPowerBIDataSourceVersion: powerBI_V3",
    "\tsourceQueryCulture: en-GB",
    "",
    "\tdataAccessOptions",
    "\t\tlegacyRedirects",
    "\t\treturnErrorValuesAsNull",
    ""
]

model_lines.extend(
    f"ref table {name}" for name in table_names
)

write_text(
    DEFINITION / "model.tmdl",
    "\n".join(model_lines) + "\n"
)

write_text(
    DEFINITION / "relationships.tmdl",
    "\n".join(relationship_blocks)
)

# Semantic model project metadata.

write_json(
    MODEL / "definition.pbism",
    {
        "$schema": (
            SCHEMA
            + "/item/semanticModel/definitionProperties/1.0.0/schema.json"
        ),
        "version": "4.0",
        "settings": {}
    }
)

# Connect the report to the local semantic model.

write_json(
    REPORT / "definition.pbir",
    {
        "$schema": (
            SCHEMA
            + "/item/report/definitionProperties/2.0.0/schema.json"
        ),
        "version": "4.0",
        "datasetReference": {
            "byPath": {
                "path": "../NexusDW.SemanticModel"
            }
        }
    }
)

# Report definition.

write_json(
    REPORT_DEF / "version.json",
    {
        "$schema": (
            SCHEMA
            + "/item/report/definition/versionMetadata/1.0.0/schema.json"
        ),
        "version": "2.0.0"
    }
)

write_json(
    REPORT_DEF / "report.json",
    {
        "$schema": (
            SCHEMA
            + "/item/report/definition/report/1.0.0/schema.json"
        ),
        "layoutOptimization": "None",
        "themeCollection": {
            "baseTheme": {
                "name": "CY24SU06",
                "reportVersionAtImport": "5.55",
                "type": "SharedResources"
            }
        }
    }
)

page_names = [
    "Executive Overview",
    "Sales Intelligence",
    "Inventory Intelligence",
    "Logistics Intelligence",
    "Financial Intelligence",
    "Procurement Intelligence",
    "Data Quality and Engineering"
]

page_order = []

for index, title in enumerate(page_names):

    page_id = hashlib.sha1(
        title.encode("utf-8")
    ).hexdigest()[:20]

    page_order.append(page_id)

    page_directory = PAGES / page_id

    (page_directory / "visuals").mkdir(
        parents=True,
        exist_ok=True
    )

    write_json(
        page_directory / "page.json",
        {
            "$schema": (
                SCHEMA
                + "/item/report/definition/page/1.0.0/schema.json"
            ),
            "name": page_id,
            "displayName": title,
            "displayOption": "FitToPage",
            "height": 900,
            "width": 1600
        }
    )

    print(f"Report page generated: {title}")

write_json(
    PAGES / "pages.json",
    {
        "$schema": (
            SCHEMA
            + "/item/report/definition/pagesMetadata/1.0.0/schema.json"
        ),
        "pageOrder": page_order,
        "activePageName": page_order[0]
    }
)

# Main Power BI Project entry point.

write_json(
    PROJECT / "NexusDW.pbip",
    {
        "$schema": (
            SCHEMA
            + "/pbip/pbipProperties/1.0.0/schema.json"
        ),
        "version": "1.0",
        "artifacts": [
            {
                "report": {
                    "path": "NexusDW.Report"
                }
            }
        ],
        "settings": {
            "enableAutoRecovery": True
        }
    }
)

# Prevent local caches and sensitive detailed
# exports from accidentally entering Git.

ignore_path = ROOT / ".gitignore"

ignore_content = (
    ignore_path.read_text(encoding="utf-8-sig")
    if ignore_path.exists() else ""
)

rules = [
    "**/.pbi/cache.abf",
    "**/.pbi/localSettings.json",
    "**/.pbi/unappliedChanges.json",
    "**/.pbi/editorSettings.json",
    "reports/powerbi/semantic_model/data/",
    "*.pbix"
]

existing = set(ignore_content.splitlines())

new_rules = [
    rule for rule in rules
    if rule not in existing
]

if new_rules:
    write_text(
        ignore_path,
        ignore_content.rstrip()
        + "\n\n# Power BI local data and caches\n"
        + "\n".join(new_rules)
        + "\n"
    )

print("=" * 75)
print(f"Semantic model tables: {len(table_names)}")
print(f"Relationships: {len(relationship_blocks)}")
print(f"DAX measures expected: {manifest['measure_count']}")
print(f"Report pages generated: {len(page_order)}")
print("Report canvas: 1600 x 900")
print("Git exclusions configured.")
print()
print(f"Power BI Project: {PROJECT / 'NexusDW.pbip'}")
print("PBIP project generation completed successfully.")
