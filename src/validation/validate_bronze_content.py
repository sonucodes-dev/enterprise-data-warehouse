from sqlalchemy import text

from src.utils.database import get_engine
from src.ingestion.synthetic_csv_reader import read_synthetic_records
from src.validation.synthetic_manifest_validator import (
    validate_synthetic_manifest
)

manifest = validate_synthetic_manifest()
engine = get_engine()

total_records = 0
total_errors = 0

print("\nBRONZE CONTENT RECONCILIATION")
print("-" * 75)

try:
    with engine.connect() as connection:
        for name, dataset in manifest["datasets"].items():

            target = dataset["target_table"]

            if target != f"bronze.raw_{name}" or not name.isidentifier():
                raise ValueError(f"Invalid target: {target}")

            columns = dataset["columns"] + ["source_row_number"]

            column_sql = ", ".join(
                '"' + column.replace('"', '""') + '"'
                for column in columns
            )

            query = text(f"""
                SELECT {column_sql}
                FROM {target}
                WHERE source_checksum = :checksum
                ORDER BY source_row_number
            """)

            result = connection.execution_options(
                stream_results=True,
                max_row_buffer=5000
            ).execute(
                query,
                {"checksum": dataset["sha256"]}
            )

            errors = 0
            count = 0

            source_records = read_synthetic_records(dataset)

            try:
                for source, stored in zip(
                    source_records,
                    result.mappings(),
                    strict=True
                ):
                    count += 1

                    if any(
                        source[column] != stored[column]
                        for column in columns
                    ):
                        errors += 1

                if count != dataset["expected_records"]:
                    raise ValueError(f"Record count mismatch: {name}")

            finally:
                result.close()
                source_records.close()

            total_records += count
            total_errors += errors

            status = "PASSED" if errors == 0 else "FAILED"

            print(
                f"{name:<25} "
                f"{count:>10,} records | "
                f"Mismatches: {errors} | {status}"
            )

    print("-" * 75)
    print(f"Total records compared: {total_records:,}")
    print(f"Total content mismatches: {total_errors}")

    if total_errors:
        raise ValueError("Bronze content reconciliation failed.")

    print("All synthetic Bronze content checks passed.")

finally:
    engine.dispose()
