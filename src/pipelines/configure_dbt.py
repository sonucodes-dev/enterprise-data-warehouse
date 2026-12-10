from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]
DBT = ROOT / "dbt"

directories = [
    "models",
    "models/staging",
    "models/intermediate",
    "models/marts",
    "models/marts/sales",
    "models/marts/inventory",
    "models/marts/logistics",
    "models/marts/finance",
    "models/marts/procurement",
    "models/marts/executive",
    "tests",
    "macros",
    "seeds",
    "snapshots",
    "analyses"
]

for directory in directories:
    (DBT / directory).mkdir(
        parents=True,
        exist_ok=True
    )


project = {
    "name": "nexus_dw",
    "version": "1.0.0",
    "config-version": 2,
    "profile": "nexus_dw",
    "model-paths": ["models"],
    "test-paths": ["tests"],
    "macro-paths": ["macros"],
    "seed-paths": ["seeds"],
    "snapshot-paths": ["snapshots"],
    "analysis-paths": ["analyses"],
    "clean-targets": ["target", "dbt_packages"],
    "models": {
        "nexus_dw": {
            "staging": {
                "+materialized": "view"
            },
            "intermediate": {
                "+materialized": "view"
            },
            "marts": {
                "+materialized": "table"
            }
        }
    }
}

(DBT / "dbt_project.yml").write_text(
    yaml.safe_dump(project, sort_keys=False),
    encoding="utf-8"
)


profile = {
    "nexus_dw": {
        "target": "dev",
        "outputs": {
            "dev": {
                "type": "postgres",
                "host": "{{ env_var('DB_HOST', 'localhost') }}",
                "port": "{{ env_var('DB_PORT', '5432') | int }}",
                "user": "{{ env_var('DB_USER') }}",
                "password": "{{ env_var('DBT_ENV_SECRET_PASSWORD') }}",
                "dbname": "{{ env_var('DB_NAME', 'nexus_dw') }}",
                "schema": "marts",
                "threads": 4,
                "connect_timeout": 15
            }
        }
    }
}

(DBT / "profiles.yml").write_text(
    yaml.safe_dump(profile, sort_keys=False),
    encoding="utf-8"
)


tables = [
    ("dim_date", "date_key",
     "Calendar and reporting date dimension"),

    ("dim_product", "product_key",
     "Canonical historical retail product dimension"),

    ("dim_customer", "customer_key",
     "Historical customer dimension including unknown member"),

    ("dim_country", "country_key",
     "Conformed geographic dimension"),

    ("dim_warehouse", "warehouse_key",
     "Simulated warehouse master dimension"),

    ("dim_supplier", "supplier_key",
     "Simulated supplier master dimension"),

    ("dim_carrier", "carrier_key",
     "Simulated logistics carrier dimension"),

    ("dim_finance_account", "finance_account_key",
     "Simulated financial account classification"),

    ("fact_retail_sales", "sales_key",
     "Historical invoice-line fact including adjustments"),

    ("fact_inventory_movements", "inventory_key",
     "Simulated inventory movement fact"),

    ("fact_shipment_events", "shipment_event_key",
     "Simulated shipment lifecycle event fact"),

    ("fact_shipments", "shipment_key",
     "One row per completed simulated shipment"),

    ("fact_finance", "finance_key",
     "Simulated financial transactions; not a complete ledger"),

    ("fact_procurement", "procurement_key",
     "Simulated purchase order fact"),

    ("fact_opening_inventory", "opening_inventory_key",
     "Normalized opening inventory snapshot"),

    ("bridge_product_supplier", "bridge_key",
     "Simulated product-supplier relationships")
]

source_tables = []

for name, primary_key, description in tables:

    source_tables.append({
        "name": name,
        "description": description,
        "columns": [
            {
                "name": primary_key,
                "description": "Unique warehouse key",
                "data_tests": [
                    "not_null",
                    "unique"
                ]
            }
        ]
    })


sources = {
    "version": 2,
    "sources": [
        {
            "name": "gold",
            "description": (
                "NexusDW validated dimensional warehouse. "
                "Contains historical retail data and "
                "clearly identified simulated operations."
            ),
            "schema": "gold",
            "tables": source_tables
        }
    ]
}

(DBT / "models/sources.yml").write_text(
    yaml.safe_dump(sources, sort_keys=False),
    encoding="utf-8"
)


# Pin direct dependencies for reproducible installations.

requirements = ROOT / "requirements.txt"

lines = requirements.read_text(
    encoding="utf-8-sig"
).splitlines()

lines = [
    line for line in lines
    if not line.strip().lower().startswith(
        ("dbt-core", "dbt-postgres")
    )
]

lines.extend([
    "dbt-core==1.12.8",
    "dbt-postgres==1.11.0"
])

requirements.write_text(
    "\n".join(lines) + "\n",
    encoding="utf-8"
)


# Load environment credentials and run dbt without
# printing or storing the actual database password.

runner = '''from pathlib import Path
import os
import subprocess
import sys

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")

environment = os.environ.copy()

environment["DBT_ENV_SECRET_PASSWORD"] = environment["DB_PASSWORD"]

command = [
    "dbt",
    *sys.argv[1:],
    "--project-dir", str(ROOT / "dbt"),
    "--profiles-dir", str(ROOT / "dbt")
]

result = subprocess.run(
    command,
    env=environment,
    cwd=ROOT / "dbt"
)

sys.exit(result.returncode)
'''

(ROOT / "src/utils/dbt_runner.py").write_text(
    runner,
    encoding="utf-8"
)

print("NEXUSDW DBT CONFIGURATION")
print("-" * 60)
print(f"Project directories configured: {len(directories)}")
print(f"Gold source tables registered: {len(tables)}")
print(f"Source-level tests generated: {len(tables) * 2}")
print("Database credentials: Environment variables")
print("Target schema: marts")
print("Worker threads: 4")
print("Project configuration completed.")
