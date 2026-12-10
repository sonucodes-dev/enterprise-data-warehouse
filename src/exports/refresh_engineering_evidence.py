from pathlib import Path
from datetime import datetime, timezone
import csv
import json
import shutil

ROOT = Path.cwd()
WEB = ROOT / "apps/web"
SRC = WEB / "src"
PUBLIC = WEB / "public/data/engineering"

BACKUP = (
    ROOT / "data/processed/web_source_backups"
    / ("engineering_" + datetime.now().strftime("%Y%m%d_%H%M%S_%f"))
)

# Evidence refresh does not modify frontend source.
PUBLIC.mkdir(parents=True, exist_ok=True)

def write(relative, content):
    path = SRC / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content.strip() + "\n", encoding="utf-8")
    print(f"CREATED: {relative}")

def export(name, content):
    path = PUBLIC / (name + ".json")
    path.write_text(
        json.dumps(content, indent=2, default=str),
        encoding="utf-8"
    )
    print(f"EXPORTED: {path.name}")

def read_json(path):
    return path.read_text(encoding="utf-8-sig")

print("=" * 80)
print("NEXUSDW ENGINEERING WORKSPACE")
print("=" * 80)

# ==========================================================
# ENGINEERING EVIDENCE EXPORT
# ==========================================================

from sqlalchemy import text
from src.utils.database import get_engine

engine = get_engine()

pipeline_runs = []
warehouse_tables = []

try:
    with engine.connect() as connection:

        result = connection.execute(text("""
            SELECT
                pipeline_name,
                status,
                started_at,
                completed_at,
                records_read,
                records_loaded,
                records_rejected,
                records_skipped
            FROM audit.pipeline_runs
            ORDER BY started_at DESC
            LIMIT 100
        """))

        for row in result.mappings():
            record = dict(row)

            start = record.get("started_at")
            end = record.get("completed_at")

            record["duration_seconds"] = (
                round((end - start).total_seconds(), 3)
                if start and end else None
            )

            pipeline_runs.append(record)

        result = connection.execute(text("""
            SELECT
                table_schema,
                table_name,
                table_type
            FROM information_schema.tables
            WHERE table_schema IN (
                'bronze', 'silver', 'gold',
                'marts', 'audit', 'quarantine'
            )
            ORDER BY table_schema, table_name
        """))

        warehouse_tables = [
            dict(row) for row in result.mappings()
        ]

finally:
    engine.dispose()

export("pipelines", {
    "source": "Recorded PostgreSQL audit history",
    "exported_at": datetime.now(timezone.utc).isoformat(),
    "runs": pipeline_runs,
})

export("architecture", {
    "tables": warehouse_tables,
    "layers": [
        {
            "name": "Sources",
            "description": "Historical retail and simulated operational records"
        },
        {
            "name": "Bronze",
            "description": "Source-aligned ingestion and raw lineage"
        },
        {
            "name": "Silver",
            "description": "Validated and standardized records"
        },
        {
            "name": "Gold",
            "description": "Dimensional warehouse and business facts"
        },
        {
            "name": "Marts",
            "description": "Business-ready analytical aggregates"
        }
    ]
})

# ==========================================================
# DATA QUALITY EVIDENCE
# ==========================================================

quality_path = ROOT / "reports/data_quality/export_validation.json"
dbt_path = ROOT / "dbt/target/run_results.json"

quality = json.loads(read_json(quality_path))
dbt = json.loads(read_json(dbt_path))

tests = []

for result in dbt.get("results", []):
    unique_id = result.get("unique_id", "")

    if not unique_id.startswith("test."):
        continue

    tests.append({
        "test": unique_id.split(".")[-1],
        "status": result.get("status"),
        "execution_seconds": result.get("execution_time"),
        "failures": result.get("failures"),
    })

allowed_quality_fields = [
    "status",
    "datasets_validated",
    "files_validated",
    "analytical_rows_validated",
    "cross_format_cell_comparisons",
    "executive_kpis_validated",
]

export("quality", {
    "export_validation": {
        key: quality.get(key)
        for key in allowed_quality_fields
    },
    "dbt_tests": tests,
    "tests_total": len(tests),
    "tests_passed": sum(
        str(test["status"]).lower() == "pass"
        for test in tests
    ),
    "source": "Recorded dbt and export validation artifacts"
})

# ==========================================================
# BENCHMARK EVIDENCE
# ==========================================================

benchmark_path = ROOT / "docs/benchmarks/benchmark_summary.csv"

with benchmark_path.open(
    encoding="utf-8-sig", newline=""
) as file:
    benchmarks = list(csv.DictReader(file))

export("benchmarks", {
    "source": "Recorded local PostgreSQL benchmarks",
    "methodology": (
        "Five measured warm-cache executions per variant. "
        "Gold and mart query results were checked for equivalence. "
        "Server execution time only."
    ),
    "rows": benchmarks
})

# ==========================================================


print("=" * 80)
print("ENGINEERING EVIDENCE REFRESH COMPLETED")
print(f"Warehouse objects: {len(warehouse_tables)}")
print(f"Pipeline runs: {len(pipeline_runs)}")
print(f"dbt tests: {len(tests)}")
print(f"Benchmark scenarios: {len(benchmarks)}")
print("Frontend source: UNCHANGED")
print("=" * 80)
