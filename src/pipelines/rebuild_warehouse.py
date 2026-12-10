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
