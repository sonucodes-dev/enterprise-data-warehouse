from pathlib import Path

from sqlalchemy import text

from src.utils.database import get_engine
from src.validation.synthetic_manifest_validator import (
    load_synthetic_manifest
)

ROOT = Path(__file__).resolve().parents[2]

INTEGER_COLUMNS = {
    "quantity_change",
    "opening_quantity",
    "capacity",
    "lead_time_days",
    "supplier_rank",
    "event_sequence",
    "total_units",
    "package_count",
    "ordered_quantity",
    "received_quantity",
    "rejected_quantity",
    "accepted_quantity",
    "outstanding_quantity",
    "expected_lead_time_days",
    "actual_lead_time_days",
    "delay_days",
    "payment_terms_days",
    "customer_id"
}

NUMERIC_COLUMNS = {
    "unit_cost",
    "amount",
    "signed_amount",
    "weight_per_package_kg",
    "total_weight_kg",
    "shipping_cost_gbp",
    "delivery_duration_hours",
    "delay_hours",
    "reliability_score",
    "rejection_rate",
    "fulfillment_rate",
    "ordered_value",
    "received_value",
    "rejected_value",
    "accepted_value",
    "outstanding_value"
}

DATE_COLUMNS = {
    "movement_date",
    "transaction_date",
    "snapshot_date",
    "order_date",
    "expected_delivery_date",
    "actual_delivery_date"
}

TIMESTAMP_COLUMNS = {
    "event_timestamp",
    "promised_delivery_at"
}

BOOLEAN_COLUMNS = {
    "is_on_time",
    "is_primary_supplier"
}

NULLABLE_COLUMNS = {
    "finance": {
        "warehouse_id",
        "reference_id"
    },
    "procurement": {
        "actual_delivery_date",
        "actual_lead_time_days",
        "delay_days",
        "is_on_time",
        "rejection_rate"
    }
}

BUSINESS_KEYS = {
    "inventory": ["movement_id"],
    "shipments": ["event_id"],
    "finance": ["transaction_id"],
    "procurement": ["purchase_order_id"],
    "opening_inventory": ["warehouse_id", "stock_code", "snapshot_date"],
    "warehouses": ["warehouse_id"],
    "suppliers": ["supplier_id"],
    "carriers": ["carrier_id"],
    "finance_accounts": ["transaction_type"],
    "product_suppliers": ["stock_code", "supplier_id"]
}


def quote(name):
    return '"' + name.replace('"', '""') + '"'


def get_data_type(column):
    if column in INTEGER_COLUMNS:
        return "INTEGER"

    if column in NUMERIC_COLUMNS:
        return "NUMERIC"

    if column in DATE_COLUMNS:
        return "DATE"

    if column in TIMESTAMP_COLUMNS:
        return "TIMESTAMP"

    if column in BOOLEAN_COLUMNS:
        return "BOOLEAN"

    return "TEXT"


def generate_ddl():
    manifest = load_synthetic_manifest()
    statements = []

    print("SYNTHETIC SILVER TABLE GENERATION")
    print("-" * 70)

    for name, dataset in manifest["datasets"].items():

        columns = [
            "silver_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY",
            (
                "source_raw_id BIGINT NOT NULL UNIQUE "
                f"REFERENCES bronze.{quote('raw_' + name)}(raw_id)"
            )
        ]

        for column in dataset["columns"]:
            data_type = get_data_type(column)

            nullable = column in NULLABLE_COLUMNS.get(
                name, set()
            )

            constraint = "" if nullable else " NOT NULL"

            columns.append(
                f"{quote(column)} {data_type}{constraint}"
            )

        columns.extend([
            "source_file TEXT NOT NULL",
            "source_row_number BIGINT NOT NULL",
            "source_checksum TEXT NOT NULL",
            (
                "pipeline_run_id UUID NOT NULL "
                "REFERENCES audit.pipeline_runs(run_id)"
            ),
            (
                "transformed_at TIMESTAMPTZ NOT NULL "
                "DEFAULT CURRENT_TIMESTAMP"
            ),
            "CHECK (data_origin = 'synthetic')"
        ])

        keys = BUSINESS_KEYS[name]

        if not set(keys).issubset(dataset["columns"]):
            raise ValueError(f"Invalid business keys: {name}")

        key_sql = ", ".join(quote(key) for key in keys)

        columns.append(f"UNIQUE ({key_sql})")

        if "currency" in dataset["columns"]:
            columns.append("CHECK (currency = 'GBP')")

        definition = ",\n    ".join(columns)

        statement = (
            f"CREATE TABLE IF NOT EXISTS silver.{quote(name)} (\n"
            f"    {definition}\n"
            f");"
        )

        statements.append(statement)

        print(
            f"silver.{name:<25} "
            f"{len(dataset['columns']):>3} source columns"
        )

    output = (
        ROOT / "warehouse" / "ddl"
        / "07_create_synthetic_silver_tables.sql"
    )

    output.write_text(
        "BEGIN;\n\n"
        + "\n\n".join(statements)
        + "\n\nCOMMIT;\n",
        encoding="utf-8"
    )

    engine = get_engine()

    try:
        with engine.begin() as connection:
            for statement in statements:
                connection.execute(text(statement))

        print("-" * 70)
        print(f"Silver tables created or already present: {len(statements)}")
        print(f"DDL saved: {output}")
        print("Synthetic Silver table creation completed.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    generate_ddl()
