from src.utils.database import get_engine
from src.utils.logger import get_logger
from src.utils.audit import start_run, finish_run
from src.utils.batch_processor import create_batches

from src.validation.synthetic_manifest_validator import (
    validate_synthetic_manifest
)
from src.ingestion.synthetic_csv_reader import (
    read_synthetic_records
)
from src.ingestion.synthetic_bronze_loader import (
    load_synthetic_batch
)

logger = get_logger("synthetic_ingestion")

BATCH_SIZE = 5000


def ingest_dataset(engine, name, dataset):
    run_id = start_run(f"synthetic_ingestion_{name}")

    records_read = 0
    records_loaded = 0
    records = None

    try:
        logger.info(f"Starting ingestion: {name}")

        records = read_synthetic_records(dataset)

        for batch_number, batch in enumerate(
            create_batches(records, BATCH_SIZE),
            start=1
        ):
            records_read += len(batch)

            with engine.begin() as connection:
                loaded = load_synthetic_batch(
                    connection,
                    dataset,
                    batch,
                    run_id
                )

                if not 0 <= loaded <= len(batch):
                    raise ValueError("Invalid inserted record count.")

            records_loaded += loaded

            logger.info(
                f"{name} | Batch {batch_number} | "
                f"Read: {records_read:,} | "
                f"Loaded: {records_loaded:,}"
            )

        if records_read != dataset["expected_records"]:
            raise ValueError(f"Record count mismatch: {name}")

        skipped = records_read - records_loaded

        finish_run(
            run_id,
            status="success",
            records_read=records_read,
            records_loaded=records_loaded,
            records_rejected=0,
            records_skipped=skipped
        )

        logger.info(
            f"{name} completed | "
            f"Read: {records_read:,} | "
            f"Loaded: {records_loaded:,} | "
            f"Skipped: {skipped:,}"
        )

        return records_read, records_loaded, skipped

    except Exception as error:
        finish_run(
            run_id,
            status="failed",
            records_read=records_read,
            records_loaded=records_loaded,
            records_rejected=0,
            error_message=str(error)
        )

        logger.exception(f"Ingestion failed: {name}")
        raise

    finally:
        if records is not None:
            records.close()


def run_pipeline():
    manifest = validate_synthetic_manifest()
    engine = get_engine()

    total_read = 0
    total_loaded = 0
    total_skipped = 0

    try:
        for name, dataset in manifest["datasets"].items():
            read, loaded, skipped = ingest_dataset(
                engine, name, dataset
            )

            total_read += read
            total_loaded += loaded
            total_skipped += skipped

        print("\nSYNTHETIC INGESTION SUMMARY")
        print("-" * 65)
        print(f"Datasets processed: {len(manifest['datasets'])}")
        print(f"Total records read: {total_read:,}")
        print(f"Total records loaded: {total_loaded:,}")
        print(f"Total records skipped: {total_skipped:,}")
        print("Synthetic ingestion completed successfully.")

    finally:
        engine.dispose()


if __name__ == "__main__":
    run_pipeline()
