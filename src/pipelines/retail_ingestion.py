from src.utils.database import get_engine
from src.utils.config_loader import load_source_config
from src.utils.logger import get_logger
from src.utils.audit import start_run, finish_run
from src.utils.batch_processor import create_batches
from src.validation.source_validator import validate_source
from src.ingestion.excel_reader import read_retail_records
from src.ingestion.bronze_loader import load_batch


logger = get_logger("retail_ingestion")


def run_pipeline():
    config = load_source_config()
    file_path = validate_source()

    run_id = start_run("retail_bronze_ingestion")
    engine = get_engine()

    total_read = 0
    total_loaded = 0

    records = read_retail_records(file_path)

    try:
        logger.info("Retail ingestion started.")

        for batch_number, batch in enumerate(
            create_batches(records, 5000), start=1
        ):
            total_read += len(batch)

            with engine.begin() as connection:
                inserted = load_batch(
                    connection,
                    batch,
                    file_path.name,
                    config["sha256"],
                    run_id
                )

            total_loaded += inserted

            logger.info(
                f"Batch {batch_number} | "
                f"Read: {total_read:,} | "
                f"Loaded: {total_loaded:,}"
            )

        if total_read != config["expected_records"]:
            raise ValueError("Unexpected source record count.")

        finish_run(
            run_id,
            "success",
            records_read=total_read,
            records_loaded=total_loaded,
            records_skipped=total_read - total_loaded
        )

        logger.info("Retail ingestion completed successfully.")

    except Exception as error:
        finish_run(
            run_id,
            "failed",
            records_read=total_read,
            records_loaded=total_loaded,
            error_message=str(error)
        )

        logger.exception("Retail ingestion failed.")
        raise

    finally:
        records.close()
        engine.dispose()


if __name__ == "__main__":
    run_pipeline()
