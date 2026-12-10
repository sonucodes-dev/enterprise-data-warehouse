from pathlib import Path
import json
import ast

ROOT = Path.cwd()

def write(relative, content):
    path = ROOT / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        content.strip() + "\n",
        encoding="utf-8"
    )
    print(f"CREATED: {relative}")

# ==========================================================
# 297 - REPRODUCIBLE SOURCE DOWNLOAD
# ==========================================================

write("src/ingestion/download_retail_source.py", r"""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import hashlib
import requests

ROOT = Path(__file__).resolve().parents[2]

DESTINATION = (
    ROOT / "data/raw/real/online_retail_II.xlsx"
)

SOURCE_URL = (
    "https://archive.ics.uci.edu/static/public/"
    "502/online+retail+ii.zip"
)

EXPECTED_SHA256 = (
    "bcbe73b35f5b7babf197fb0cb983a11f"
    "5d9ff929078d4aa53d171b1f2df2e980"
)

def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    DESTINATION.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if DESTINATION.exists():
        if checksum(DESTINATION) != EXPECTED_SHA256:
            raise RuntimeError(
                "Existing source checksum mismatch"
            )

        print("Existing retail source: VERIFIED")
        return

    print("Downloading UCI Online Retail II...")

    response = requests.get(
        SOURCE_URL,
        timeout=(30, 300),
    )

    response.raise_for_status()

    with ZipFile(BytesIO(response.content)) as archive:
        candidates = [
            name for name in archive.namelist()
            if Path(name).name.lower()
            == "online_retail_ii.xlsx"
        ]

        if len(candidates) != 1:
            raise RuntimeError(
                "Unexpected source archive structure"
            )

        content = archive.read(candidates[0])

    digest = hashlib.sha256(content).hexdigest()

    if digest != EXPECTED_SHA256:
        raise RuntimeError(
            "Downloaded workbook checksum mismatch"
        )

    temporary = DESTINATION.with_suffix(".xlsx.tmp")

    temporary.write_bytes(content)
    temporary.replace(DESTINATION)

    print("Source download: PASSED")
    print(f"Bytes: {len(content):,}")
    print(f"SHA256: {digest}")

if __name__ == "__main__":
    main()
""")

# ==========================================================
# 298 - PUBLIC EXPORT SAFETY GATE
# ==========================================================

write("src/validation/sanitize_public_exports.py", r"""
from pathlib import Path
import hashlib
import json
import re
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]

PUBLIC = ROOT / "apps/web/public/data"
CATALOG = PUBLIC / "catalog.json"

APPROVED = {
    "mart_sales_daily",
    "mart_sales_monthly",
    "mart_sales_product",
    "mart_sales_country",
    "mart_inventory_stock",
    "mart_inventory_warehouse",
    "mart_inventory_monthly",
    "mart_logistics_monthly",
    "mart_logistics_carrier",
    "mart_logistics_country",
    "mart_finance_monthly",
    "mart_finance_department",
    "mart_procurement_monthly",
    "mart_procurement_supplier",
    "mart_procurement_status",
    "mart_executive_kpis",
    "analytics_01_monthly_sales_growth",
    "analytics_02_running_sales_total",
    "analytics_03_product_pareto_analysis",
    "analytics_05_customer_cohort_retention",
    "analytics_06_country_sales_contribution",
    "analytics_07_inventory_abc_analysis",
    "analytics_08_inventory_stock_alerts",
    "analytics_09_carrier_performance_ranking",
    "analytics_10_supplier_performance_ranking",
    "analytics_11_finance_expense_contribution",
    "analytics_12_shipment_delivery_percentiles",
}

BLOCKED_FIELDS = {
    "customer_id",
    "customer_key",
    "customerid",
    "invoice_id",
    "invoice_no",
    "invoice_number",
    "invoice",
    "email",
    "phone",
    "password",
    "db_password",
    "access_token",
    "secret",
    "connection_string",
}

def normalize_field(name):
    return re.sub(
        r"[^a-z0-9]",
        "",
        str(name).lower(),
    )

BLOCKED_NORMALIZED = {
    normalize_field(field)
    for field in BLOCKED_FIELDS
}

def main():
    catalog = json.loads(
        CATALOG.read_text(encoding="utf-8-sig")
    )

    accepted = [
        dataset
        for dataset in catalog["datasets"]
        if dataset["name"] in APPROVED
    ]

    names = {
        dataset["name"]
        for dataset in accepted
    }

    if names != APPROVED:
        raise RuntimeError(
            "Public dataset inventory mismatch: "
            + str(sorted(APPROVED - names))
        )

    if len(accepted) != len(APPROVED):
        raise RuntimeError(
            "Duplicate public dataset names"
        )

    validated_files = set()

    for dataset in accepted:
        name = dataset["name"]

        expected_columns = list(dataset["columns"])

        for field in expected_columns:
            if normalize_field(field) in BLOCKED_NORMALIZED:
                raise RuntimeError(
                    f"Restricted field: {name}.{field}"
                )

        for extension in ["json", "parquet"]:
            metadata = dataset[extension]

            expected_url = (
                f"data/{extension}/{name}.{extension}"
            )

            if metadata["url"].lstrip("/") != expected_url:
                raise RuntimeError(
                    f"Unexpected dataset path: {name}"
                )

            path = (
                PUBLIC / extension /
                f"{name}.{extension}"
            )

            if not path.is_file():
                raise FileNotFoundError(path)

            if path.stat().st_size != metadata["size_bytes"]:
                raise RuntimeError(
                    f"File size mismatch: {name}"
                )

            digest = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

            if digest != metadata["sha256"]:
                raise RuntimeError(
                    f"Checksum mismatch: {name}"
                )

            if extension == "json":
                rows = json.loads(
                    path.read_text(encoding="utf-8-sig")
                )

                if not isinstance(rows, list):
                    raise RuntimeError(
                        f"Invalid JSON records: {name}"
                    )

                if len(rows) != dataset["records"]:
                    raise RuntimeError(
                        f"JSON row count mismatch: {name}"
                    )

                for row in rows:
                    if set(row) != set(expected_columns):
                        raise RuntimeError(
                            f"JSON schema mismatch: {name}"
                        )

            else:
                parquet = pq.ParquetFile(path)

                if parquet.metadata.num_rows != dataset["records"]:
                    raise RuntimeError(
                        f"Parquet row count mismatch: {name}"
                    )

                if set(parquet.schema_arrow.names) != set(expected_columns):
                    raise RuntimeError(
                        f"Parquet schema mismatch: {name}"
                    )

            validated_files.add(path.resolve())

        print(f"PASS: {name}")

    # Remove unapproved generated files from the public
    # directories only. Private analytical exports remain.

    removed = 0

    for extension in ["json", "parquet"]:
        directory = PUBLIC / extension

        for path in directory.iterdir():
            if (
                path.is_file()
                and path.resolve() not in validated_files
            ):
                path.unlink()
                removed += 1
                print(f"EXCLUDED: {path.name}")

    catalog["datasets"] = accepted
    catalog["dataset_count"] = len(accepted)

    CATALOG.write_text(
        json.dumps(catalog, indent=2),
        encoding="utf-8"
    )

    print("=" * 70)
    print(f"Approved public datasets: {len(accepted)}")
    print(f"Validated public files: {len(validated_files)}")
    print(f"Unapproved files removed: {removed}")
    print("Customer-level RFM export: EXCLUDED")
    print("Public export safety gate: PASSED")
    print("=" * 70)

if __name__ == "__main__":
    main()
""")

# ==========================================================
# 299 - WAREHOUSE ORCHESTRATOR
# ==========================================================

write("src/pipelines/rebuild_warehouse.py", r'''
from pathlib import Path
from datetime import datetime, timezone
import argparse
import os
import shutil
import subprocess
import sys
import time
import json

ROOT = Path(__file__).resolve().parents[2]

EXPECTED_DATABASE = "nexus_dw_ci"

SCHEMAS = [
    "bronze",
    "silver",
    "gold",
    "marts",
    "audit",
    "quarantine",
]

STAGES = [
    ("module", "src.ingestion.download_retail_source"),

    ("sql", "warehouse/ddl/01_create_schemas.sql"),
    ("sql", "warehouse/ddl/02_create_bronze_tables.sql"),
    ("sql", "warehouse/ddl/03_create_audit_tables.sql"),

    ("module", "src.pipelines.retail_ingestion"),

    ("module", "src.generators.export_opening_inventory"),
    ("module", "src.generators.export_inventory"),
    ("module", "src.generators.export_shipments"),
    ("module", "src.generators.export_finance"),
    ("module", "src.generators.export_procurement"),
    ("module", "src.generators.export_master_data"),
    ("module", "src.generators.generate_synthetic_manifest"),

    ("sql", "warehouse/ddl/04_create_synthetic_bronze_tables.sql"),

    ("module", "src.pipelines.synthetic_ingestion"),

    ("sql", "warehouse/ddl/05_create_quarantine_tables.sql"),
    ("sql", "warehouse/ddl/06_create_silver_retail.sql"),
    ("sql", "warehouse/ddl/07_create_synthetic_silver_tables.sql"),

    ("sql", "warehouse/procedures/01_classify_retail_product.sql"),
    ("sql", "warehouse/procedures/02_classify_retail_transaction.sql"),
    ("sql", "warehouse/procedures/03_validate_retail_record.sql"),
    ("sql", "warehouse/procedures/04_retail_transformation_view.sql"),

    ("module", "src.pipelines.retail_silver_transformation"),
    ("module", "src.pipelines.synthetic_silver_transformation"),

    ("sql", "warehouse/ddl/08_normalize_product_keys.sql"),

    ("sql", "warehouse/ddl/09_create_gold_dimensions.sql"),
    ("sql", "warehouse/ddl/10_create_gold_facts.sql"),
    ("sql", "warehouse/ddl/11_create_gold_bridge_and_indexes.sql"),

    ("dbt", "build"),

    ("module", "src.pipelines.run_advanced_analytics"),
    ("module", "src.pipelines.benchmark_warehouse"),
    ("module", "src.exports.export_analytics"),
    ("module", "src.validation.validate_exports"),
    ("module", "src.validation.sanitize_public_exports"),
    ("module", "src.exports.refresh_engineering_evidence"),
]

def validate_plan():
    for kind, target in STAGES:
        if kind == "module":
            path = ROOT / (
                target.replace(".", "/") + ".py"
            )

            if not path.is_file():
                raise FileNotFoundError(path)

        elif kind == "sql":
            path = ROOT / target

            if not path.is_file():
                raise FileNotFoundError(path)

        elif kind == "dbt":
            if not (ROOT / "dbt/dbt_project.yml").exists():
                raise RuntimeError("dbt project missing")

def require_empty_automation_database():
    from sqlalchemy import text
    from src.utils.database import get_engine

    required = [
        "DB_HOST",
        "DB_PORT",
        "DB_NAME",
        "DB_USER",
        "DB_PASSWORD",
    ]

    if any(not os.environ.get(key) for key in required):
        raise RuntimeError(
            "Explicit automation database environment required"
        )

    if os.environ["DB_NAME"] != EXPECTED_DATABASE:
        raise RuntimeError(
            "Refusing rebuild outside nexus_dw_ci"
        )

    if os.environ["DB_HOST"] not in {
        "127.0.0.1", "localhost"
    }:
        raise RuntimeError(
            "Automation database must be local to the runner"
        )

    engine = get_engine()

    try:
        with engine.connect() as connection:
            database = connection.execute(
                text("SELECT current_database()")
            ).scalar()

            if database != EXPECTED_DATABASE:
                raise RuntimeError(
                    "Connected database failed safety validation"
                )

            existing = connection.execute(
                text("""
                    SELECT schema_name
                    FROM information_schema.schemata
                    WHERE schema_name IN (
                        'bronze', 'silver', 'gold',
                        'marts', 'audit', 'quarantine'
                    )
                """)
            ).scalars().all()

            if existing:
                raise RuntimeError(
                    "Automation database is not empty"
                )
    finally:
        engine.dispose()

    print("Database safety gate: PASSED")

def prepare_dbt_profile():
    import yaml

    profile = {
        "nexus_dw": {
            "target": "ci",
            "outputs": {
                "ci": {
                    "type": "postgres",
                    "host": os.environ["DB_HOST"],
                    "port": int(os.environ["DB_PORT"]),
                    "user": os.environ["DB_USER"],
                    "password": "{{ env_var('DBT_ENV_SECRET_PASSWORD') }}",
                    "dbname": EXPECTED_DATABASE,
                    "schema": "marts",
                    "threads": 4,
                }
            }
        }
    }

    project = yaml.safe_load(
        (ROOT / "dbt/dbt_project.yml")
        .read_text(encoding="utf-8-sig")
    )

    profile_name = project.get("profile", "nexus_dw")

    if profile_name != "nexus_dw":
        profile[profile_name] = profile.pop("nexus_dw")

    directory = ROOT / "data/processed/ci_dbt"

    directory.mkdir(parents=True, exist_ok=True)

    (directory / "profiles.yml").write_text(
        yaml.safe_dump(profile),
        encoding="utf-8"
    )

    return directory

def run_stage(kind, target, profile_dir):
    environment = os.environ.copy()

    environment["PGPASSWORD"] = environment["DB_PASSWORD"]

    environment["DBT_ENV_SECRET_PASSWORD"] = (
        environment["DB_PASSWORD"]
    )

    environment["DBT_ENGINE_MANAGE_STATE"] = "false"

    if kind == "module":
        command = [
            sys.executable,
            "-m",
            target,
        ]

    elif kind == "sql":
        executable = shutil.which("psql")

        if not executable:
            raise RuntimeError("psql client not found")

        command = [
            executable,
            "-X",
            "-w",
            "-h", environment["DB_HOST"],
            "-p", environment["DB_PORT"],
            "-U", environment["DB_USER"],
            "-d", EXPECTED_DATABASE,
            "-v", "ON_ERROR_STOP=1",
            "-f", str(ROOT / target),
        ]

    elif kind == "dbt":
        executable = shutil.which("dbt")

        if not executable:
            raise RuntimeError("dbt executable not found")

        command = [
            executable,
            target,
            "--project-dir", str(ROOT / "dbt"),
            "--profiles-dir", str(profile_dir),
            "--target", "ci",
        ]

    else:
        raise RuntimeError("Unknown stage type")

    subprocess.run(
        command,
        cwd=ROOT,
        env=environment,
        check=True,
        timeout=1800,
    )

def validate_final_warehouse():
    from sqlalchemy import text
    from src.utils.database import get_engine

    expected = {
        "gold.fact_retail_sales": 1067371,
        "gold.fact_inventory_movements": 200000,
        "gold.fact_shipment_events": 150000,
        "gold.fact_shipments": 30000,
        "gold.fact_finance": 100000,
        "gold.fact_procurement": 50000,
        "gold.fact_opening_inventory": 18498,
    }

    engine = get_engine()

    try:
        with engine.connect() as connection:
            for table, target in expected.items():
                actual = connection.execute(
                    text(f"SELECT COUNT(*) FROM {table}")
                ).scalar()

                if actual != target:
                    raise RuntimeError(
                        f"{table}: expected {target}, got {actual}"
                    )

                print(f"PASS: {table}: {actual:,}")
    finally:
        engine.dispose()

    catalog = json.loads(
        (ROOT / "apps/web/public/data/catalog.json")
        .read_text(encoding="utf-8")
    )

    if catalog["dataset_count"] != 27:
        raise RuntimeError(
            "Public catalog count mismatch"
        )

    result = json.loads(
        (ROOT / "dbt/target/run_results.json")
        .read_text(encoding="utf-8")
    )

    tests = [
        item for item in result.get("results", [])
        if item.get("unique_id", "").startswith("test.")
    ]

    if len(tests) != 186:
        raise RuntimeError(
            f"Expected 186 dbt tests, got {len(tests)}"
        )

    if any(
        item.get("status") != "pass"
        for item in tests
    ):
        raise RuntimeError("dbt test failure")

    print("dbt tests: 186/186")
    print("Public datasets: 27/27")
    print("Final warehouse validation: PASSED")

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--execute",
        action="store_true",
        help="Execute against an empty automation database",
    )

    args = parser.parse_args()

    validate_plan()

    print("=" * 75)
    print("NEXUSDW WAREHOUSE REBUILD PLAN")
    print("=" * 75)

    for index, (kind, target) in enumerate(STAGES, 1):
        print(f"{index:02d}. [{kind}] {target}")

    print(f"Total execution stages: {len(STAGES)}")

    if not args.execute:
        print("PLAN VALIDATION: PASSED")
        print("No database changes performed.")
        return

    require_empty_automation_database()

    profile_dir = prepare_dbt_profile()

    records = []
    started = time.perf_counter()

    for index, (kind, target) in enumerate(STAGES, 1):
        print(
            f"\nSTAGE {index}/{len(STAGES)}: {target}",
            flush=True,
        )

        begin = time.perf_counter()

        run_stage(kind, target, profile_dir)

        records.append({
            "stage": index,
            "kind": kind,
            "target": target,
            "status": "passed",
            "duration_seconds": round(
                time.perf_counter() - begin, 3
            ),
        })

    validate_final_warehouse()

    report = {
        "status": "PASSED",
        "database": EXPECTED_DATABASE,
        "completed_at": datetime.now(
            timezone.utc
        ).isoformat(),
        "duration_seconds": round(
            time.perf_counter() - started, 3
        ),
        "stages": records,
    }

    path = ROOT / "reports/automation_rebuild.json"

    path.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    path.write_text(
        json.dumps(report, indent=2),
        encoding="utf-8"
    )

    print("NEXUSDW AUTOMATED REBUILD: PASSED")

if __name__ == "__main__":
    main()
''')

# ==========================================================
# 300 - GITHUB ACTIONS WAREHOUSE AUTOMATION
# ==========================================================

write(".github/workflows/warehouse.yml", r"""
name: NexusDW Warehouse Rebuild

on:
  workflow_dispatch:

permissions:
  contents: read

concurrency:
  group: nexusdw-warehouse-rebuild
  cancel-in-progress: false

jobs:
  warehouse:
    name: Rebuild and validate warehouse
    runs-on: ubuntu-latest
    timeout-minutes: 90

    services:
      postgres:
        image: postgres:18
        env:
          POSTGRES_USER: nexus_ci
          POSTGRES_PASSWORD: nexus_ci_ephemeral
          POSTGRES_DB: nexus_dw_ci
        ports:
          - 5432:5432
        options: >-
          --health-cmd "pg_isready -U nexus_ci -d nexus_dw_ci"
          --health-interval 10s
          --health-timeout 5s
          --health-retries 10

    env:
      DB_HOST: 127.0.0.1
      DB_PORT: '5432'
      DB_NAME: nexus_dw_ci
      DB_USER: nexus_ci
      DB_PASSWORD: nexus_ci_ephemeral
      DBT_ENV_SECRET_PASSWORD: nexus_ci_ephemeral
      DBT_ENGINE_MANAGE_STATE: 'false'
      PYTHONUNBUFFERED: '1'

    steps:
      - name: Checkout repository
        uses: actions/checkout@v6
        with:
          persist-credentials: false

      - name: Configure Python
        uses: actions/setup-python@v6
        with:
          python-version: '3.13'
          cache: pip
          cache-dependency-path: requirements-lock.txt

      - name: Install PostgreSQL client
        run: |
          sudo apt-get update
          sudo apt-get install -y postgresql-client

      - name: Restore Python dependencies
        run: |
          python -m pip install -r requirements-lock.txt
          python -m pip check

      - name: Prepare generated directories
        run: |
          mkdir -p data/raw/real
          mkdir -p data/raw/synthetic
          mkdir -p data/processed
          mkdir -p data/quarantine
          mkdir -p data/exports
          mkdir -p reports/data_quality
          mkdir -p reports/advanced_analytics
          mkdir -p docs/benchmarks
          mkdir -p logs

      - name: Validate warehouse rebuild plan
        run: python -m src.pipelines.rebuild_warehouse

      - name: Rebuild temporary warehouse
        run: python -m src.pipelines.rebuild_warehouse --execute

      - name: Validate public analytical exports
        run: python -m src.validation.sanitize_public_exports

      - name: Upload validated public data
        uses: actions/upload-artifact@v4
        with:
          name: nexusdw-public-data
          path: apps/web/public/data/
          if-no-files-found: error
          retention-days: 7
          compression-level: 6

      - name: Upload rebuild summary
        uses: actions/upload-artifact@v4
        with:
          name: nexusdw-rebuild-summary
          path: reports/automation_rebuild.json
          if-no-files-found: error
          retention-days: 7
""")

# ==========================================================
# ADDITIONAL GENERATED FILE PROTECTION
# ==========================================================

ignore = ROOT / ".gitignore"

existing = ignore.read_text(
    encoding="utf-8-sig"
)

rules = [
    "dbt/.user.yml",
    "reports/automation_rebuild.json",
    "data/processed/ci_dbt/",
]

for rule in rules:
    if rule not in existing.splitlines():
        existing += "\n" + rule

ignore.write_text(
    existing + "\n",
    encoding="utf-8"
)

# ==========================================================
# LOCAL STATIC VALIDATION
# ==========================================================

generated = [
    "src/ingestion/download_retail_source.py",
    "src/validation/sanitize_public_exports.py",
    "src/pipelines/rebuild_warehouse.py",
]

for filename in generated:
    path = ROOT / filename

    ast.parse(
        path.read_text(encoding="utf-8")
    )

    print(f"SYNTAX PASSED: {filename}")

import yaml

workflow = yaml.load(
    (ROOT / ".github/workflows/warehouse.yml")
    .read_text(encoding="utf-8"),
    Loader=yaml.BaseLoader,
)

assert "on" in workflow
assert "workflow_dispatch" in workflow["on"]
assert "warehouse" in workflow["jobs"]

print("Workflow structure: PASSED")
print("Automation implementation generated.")
print("Local warehouse: UNCHANGED")
print("Remote execution: PENDING")
