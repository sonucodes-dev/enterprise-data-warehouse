from sqlalchemy import text

from src.utils.database import get_engine
from src.validation.synthetic_manifest_validator import (
    load_synthetic_manifest
)

manifest = load_synthetic_manifest()
engine = get_engine()

total_errors = 0

print("BRONZE SOURCE LINEAGE VALIDATION")
print("-" * 70)

try:
    with engine.connect() as connection:
        for name, dataset in manifest["datasets"].items():
            target = dataset["target_table"]

            if target != f"bronze.raw_{name}" or not name.isidentifier():
                raise ValueError(f"Invalid target: {target}")

            query = text(f"""
                SELECT
                    COUNT(*) AS total_records,

                    COUNT(*) FILTER (
                        WHERE r.source_file IS DISTINCT FROM :source_file
                    ) AS invalid_source_files,

                    COUNT(*) FILTER (
                        WHERE r.source_checksum IS DISTINCT FROM :checksum
                    ) AS invalid_checksums,

                    COUNT(*) FILTER (
                        WHERE r.data_origin IS DISTINCT FROM 'synthetic'
                    ) AS invalid_origins,

                    COUNT(*) FILTER (
                        WHERE r.source_row_number NOT BETWEEN 2 AND :last_row
                    ) AS invalid_row_numbers,

                    COUNT(*) FILTER (
                        WHERE a.run_id IS NULL
                        OR a.status IS DISTINCT FROM 'success'
                        OR a.pipeline_name IS DISTINCT FROM :pipeline_name
                    ) AS invalid_audit_references

                FROM {target} r
                LEFT JOIN audit.pipeline_runs a
                    ON r.batch_id = a.run_id
            """)

            result = connection.execute(query, {
                "source_file": dataset["file_path"],
                "checksum": dataset["sha256"],
                "last_row": dataset["expected_records"] + 1,
                "pipeline_name": f"synthetic_ingestion_{name}"
            }).mappings().one()

            errors = sum(
                value for key, value in result.items()
                if key != "total_records"
            )

            errors += abs(
                result["total_records"] - dataset["expected_records"]
            )

            total_errors += errors

            status = "PASSED" if errors == 0 else "FAILED"

            print(
                f"{name:<25} "
                f"{result['total_records']:>10,} records | "
                f"Errors: {errors} | {status}"
            )

    print("-" * 70)
    print(f"Datasets validated: {len(manifest['datasets'])}")
    print(f"Total lineage errors: {total_errors}")

    if total_errors:
        raise ValueError("Bronze lineage validation failed.")

    print("All synthetic Bronze lineage checks passed.")

finally:
    engine.dispose()
