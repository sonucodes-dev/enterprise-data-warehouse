from sqlalchemy import text

from src.utils.database import get_engine
from src.generators.generate_silver_ddl import get_data_type, quote
from src.pipelines.synthetic_silver_transformation import run_pipeline
from src.validation.synthetic_manifest_validator import load_synthetic_manifest


def validate_silver():
    manifest = load_synthetic_manifest()
    engine = get_engine()

    total_records = 0
    total_errors = 0

    print("\nSYNTHETIC SILVER RECONCILIATION")
    print("-" * 80)

    try:
        with engine.connect() as connection:
            for name, dataset in manifest["datasets"].items():
                if not name.isidentifier():
                    raise ValueError(f"Invalid dataset name: {name}")

                comparisons = []

                for column in dataset["columns"]:
                    identifier = quote(column)
                    data_type = get_data_type(column)

                    if data_type == "TEXT":
                        expected = f"b.{identifier}"
                    else:
                        expected = (
                            f"NULLIF(TRIM(b.{identifier}), '')"
                            f"::{data_type}"
                        )

                    comparisons.append(
                        f"s.{identifier} IS DISTINCT FROM {expected}"
                    )

                comparison_sql = " OR ".join(comparisons)

                query = text(f"""
                    SELECT
                        COUNT(b.raw_id) AS bronze_count,
                        COUNT(s.silver_id) AS silver_count,

                        COUNT(*) FILTER (
                            WHERE b.raw_id IS NULL
                            OR s.source_raw_id IS NULL
                        ) AS missing_records,

                        COUNT(*) FILTER (
                            WHERE {comparison_sql}
                        ) AS content_mismatches,

                        COUNT(*) FILTER (
                            WHERE ROW(
                                s.source_file,
                                s.source_checksum,
                                s.source_row_number
                            ) IS DISTINCT FROM ROW(
                                b.source_file,
                                b.source_checksum,
                                b.source_row_number
                            )
                        ) AS lineage_mismatches,

                        COUNT(*) FILTER (
                            WHERE a.run_id IS NULL
                            OR a.status IS DISTINCT FROM 'success'
                            OR a.pipeline_name IS DISTINCT FROM :pipeline
                        ) AS invalid_audit_references

                    FROM bronze.{quote('raw_' + name)} b

                    FULL OUTER JOIN silver.{quote(name)} s
                        ON b.raw_id = s.source_raw_id

                    LEFT JOIN audit.pipeline_runs a
                        ON s.pipeline_run_id = a.run_id
                """)

                result = connection.execute(
                    query,
                    {"pipeline": f"synthetic_silver_{name}"}
                ).mappings().one()

                errors = sum(
                    result[key]
                    for key in [
                        "missing_records",
                        "content_mismatches",
                        "lineage_mismatches",
                        "invalid_audit_references"
                    ]
                )

                errors += abs(
                    result["bronze_count"]
                    - dataset["expected_records"]
                )

                errors += abs(
                    result["silver_count"]
                    - dataset["expected_records"]
                )

                total_records += result["silver_count"]
                total_errors += errors

                status = "PASSED" if errors == 0 else "FAILED"

                print(
                    f"{name:<25} "
                    f"{result['silver_count']:>10,} records | "
                    f"Errors: {errors} | {status}"
                )

            quarantine_count = connection.execute(text("""
                SELECT COUNT(*)
                FROM quarantine.rejected_records
                WHERE data_origin = 'synthetic'
            """)).scalar_one()

            audit_rows = connection.execute(text("""
                SELECT
                    pipeline_name,
                    COUNT(*) AS runs,
                    COUNT(*) FILTER (
                        WHERE status = 'success'
                    ) AS successful_runs,
                    SUM(records_read) AS records_read,
                    SUM(records_loaded) AS records_loaded,
                    SUM(records_skipped) AS records_skipped,
                    SUM(records_rejected) AS records_rejected
                FROM audit.pipeline_runs
                WHERE pipeline_name LIKE 'synthetic_silver_%'
                GROUP BY pipeline_name
                ORDER BY pipeline_name
            """)).mappings().all()

            print("\nSILVER AUDIT VALIDATION")
            print("-" * 80)

            audit_errors = 0

            audit_map = {
                row["pipeline_name"]: row
                for row in audit_rows
            }

            for name, dataset in manifest["datasets"].items():
                row = audit_map.get(f"synthetic_silver_{name}")
                expected = dataset["expected_records"]

                passed = row is not None and (
                    row["runs"] == 2
                    and row["successful_runs"] == 2
                    and row["records_read"] == expected * 2
                    and row["records_loaded"] == expected
                    and row["records_skipped"] == expected
                    and row["records_rejected"] == 0
                )

                if not passed:
                    audit_errors += 1

                print(
                    f"{name:<25} "
                    f"{'PASSED' if passed else 'FAILED'}"
                )

        print("\nFINAL SILVER VALIDATION SUMMARY")
        print("-" * 80)

        print(f"Datasets validated: {len(manifest['datasets'])}")
        print(f"Synthetic records verified: {total_records:,}")
        print(f"Reconciliation errors: {total_errors}")
        print(f"Audit validation errors: {audit_errors}")
        print(f"Quarantined synthetic records: {quarantine_count:,}")

        if total_errors or audit_errors or quarantine_count:
            raise ValueError("Synthetic Silver validation failed.")

        print("All synthetic Silver validation checks passed.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    print("STARTING SILVER IDEMPOTENCY TEST")
    run_pipeline()
    validate_silver()
