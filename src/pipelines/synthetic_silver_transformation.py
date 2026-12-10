from sqlalchemy import text

from src.utils.database import get_engine
from src.utils.logger import get_logger
from src.utils.audit import start_run, finish_run
from src.generators.generate_silver_ddl import (
    get_data_type,
    NULLABLE_COLUMNS,
    quote
)
from src.validation.synthetic_manifest_validator import (
    load_synthetic_manifest
)

logger = get_logger("synthetic_silver_transformation")


def build_validation_expression(name, columns):
    rules = []

    nullable = NULLABLE_COLUMNS.get(name, set())

    for column in columns:
        identifier = quote(column)
        value = f"NULLIF(TRIM({identifier}), '')"
        data_type = get_data_type(column)

        if column not in nullable:
            rules.append(
                f"WHEN {value} IS NULL "
                f"THEN 'MISSING_{column.upper()}'"
            )

        if data_type != "TEXT":
            rules.append(
                f"WHEN {value} IS NOT NULL "
                f"AND NOT pg_input_is_valid({value}, '{data_type}') "
                f"THEN 'INVALID_{column.upper()}'"
            )

        if data_type in {"NUMERIC", "DATE", "TIMESTAMP"}:
            rules.append(
                f"WHEN LOWER({value}) IN "
                "('nan', 'infinity', '+infinity', '-infinity', "
                "'inf', '+inf', '-inf') "
                f"THEN 'INVALID_{column.upper()}'"
            )

    rules.append(
        "WHEN data_origin IS DISTINCT FROM 'synthetic' "
        "THEN 'INVALID_DATA_ORIGIN'"
    )

    if "currency" in columns:
        rules.append(
            "WHEN currency IS DISTINCT FROM 'GBP' "
            "THEN 'INVALID_CURRENCY'"
        )

    return "CASE " + " ".join(rules) + " ELSE NULL END"


def transform_dataset(engine, name, dataset):
    if not name.isidentifier():
        raise ValueError(f"Invalid dataset name: {name}")

    run_id = start_run(f"synthetic_silver_{name}")

    source = f"bronze.{quote('raw_' + name)}"
    target = f"silver.{quote(name)}"

    columns = dataset["columns"]

    validation = build_validation_expression(name, columns)

    records_read = 0
    loaded = 0
    rejected = 0
    skipped = 0

    try:
        with engine.begin() as connection:

            connection.execute(text(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"
            ))

            connection.execute(text(f"""
                CREATE TEMP TABLE synthetic_stage
                ON COMMIT DROP AS
                SELECT
                    r.*,
                    {validation} AS rejection_code
                FROM {source} r
            """))

            counts = connection.execute(text("""
                SELECT
                    COUNT(*) AS total_records,
                    COUNT(*) FILTER (
                        WHERE rejection_code IS NOT NULL
                    ) AS rejected_records
                FROM synthetic_stage
            """)).mappings().one()

            records_read = counts["total_records"]
            rejected = counts["rejected_records"]

            if records_read != dataset["expected_records"]:
                raise ValueError(f"Source count mismatch: {name}")

            connection.execute(text("""
                INSERT INTO quarantine.rejected_records (
                    source_table,
                    source_raw_id,
                    source_checksum,
                    source_row_number,
                    pipeline_run_id,
                    rejection_code,
                    rejection_reason,
                    raw_payload,
                    data_origin
                )
                SELECT
                    :source_table,
                    raw_id,
                    source_checksum,
                    source_row_number,
                    :run_id,
                    rejection_code,
                    'Synthetic validation failed: ' || rejection_code,
                    to_jsonb(s) - 'rejection_code',
                    'synthetic'
                FROM synthetic_stage s
                WHERE rejection_code IS NOT NULL
                ON CONFLICT (
                    source_table,
                    source_raw_id,
                    rejection_code
                ) DO NOTHING
            """), {
                "source_table": f"bronze.raw_{name}",
                "run_id": run_id
            })

            target_columns = ", ".join(
                quote(column) for column in columns
            )

            expressions = []

            for column in columns:
                identifier = quote(column)
                data_type = get_data_type(column)

                if data_type == "TEXT":
                    expressions.append(identifier)
                else:
                    expressions.append(
                        f"NULLIF(TRIM({identifier}), '')"
                        f"::{data_type}"
                    )

            select_columns = ", ".join(expressions)

            result = connection.execute(text(f"""
                INSERT INTO {target} (
                    source_raw_id,
                    {target_columns},
                    source_file,
                    source_row_number,
                    source_checksum,
                    pipeline_run_id
                )
                SELECT
                    raw_id,
                    {select_columns},
                    source_file,
                    source_row_number,
                    source_checksum,
                    :run_id
                FROM synthetic_stage
                WHERE rejection_code IS NULL
                ON CONFLICT (source_raw_id) DO NOTHING
            """), {"run_id": run_id})

            inserted = result.rowcount
            skipped = records_read - rejected - inserted

            if inserted < 0 or skipped < 0:
                raise ValueError("Invalid reconciliation counts.")

        loaded = inserted

        finish_run(
            run_id,
            status="success",
            records_read=records_read,
            records_loaded=loaded,
            records_rejected=rejected,
            records_skipped=skipped
        )

        logger.info(
            f"{name} | Read: {records_read:,} | "
            f"Loaded: {loaded:,} | "
            f"Rejected: {rejected:,} | "
            f"Skipped: {skipped:,}"
        )

        return records_read, loaded, rejected, skipped

    except Exception as error:
        finish_run(
            run_id,
            status="failed",
            records_read=records_read,
            records_loaded=loaded,
            error_message=str(error)
        )

        logger.exception(f"Transformation failed: {name}")
        raise


def run_pipeline():
    manifest = load_synthetic_manifest()
    engine = get_engine()

    totals = [0, 0, 0, 0]

    try:
        for name, dataset in manifest["datasets"].items():

            result = transform_dataset(
                engine, name, dataset
            )

            totals = [
                a + b for a, b in zip(totals, result)
            ]

        print("\nSYNTHETIC SILVER TRANSFORMATION SUMMARY")
        print("-" * 65)

        print(f"Datasets processed: {len(manifest['datasets'])}")

        for label, value in zip(
            ["Read", "Loaded", "Rejected", "Skipped"],
            totals
        ):
            print(f"Records {label.lower()}: {value:,}")

        print("Synthetic Silver transformation completed.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    run_pipeline()
