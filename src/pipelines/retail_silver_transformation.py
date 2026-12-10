from sqlalchemy import text

from src.utils.database import get_engine
from src.utils.logger import get_logger
from src.utils.audit import start_run, finish_run

logger = get_logger("retail_silver_transformation")

QUARANTINE_QUERY = text("""
    WITH validated AS MATERIALIZED (
        SELECT
            r.*,
            silver.validate_retail_record(
                invoice_no,
                stock_code,
                quantity,
                invoice_date,
                unit_price,
                customer_id,
                country
            ) AS rejection_code
        FROM bronze.raw_retail_transactions r
    )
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
        'bronze.raw_retail_transactions',
        raw_id,
        source_checksum,
        source_row_number,
        :run_id,
        rejection_code,
        'Retail structural validation failed: ' || rejection_code,
        to_jsonb(validated) - 'rejection_code',
        data_origin
    FROM validated
    WHERE rejection_code IS NOT NULL
    ON CONFLICT (
        source_table,
        source_raw_id,
        rejection_code
    ) DO NOTHING
""")

LOAD_QUERY = text("""
    INSERT INTO silver.retail_transactions (
        source_raw_id,
        invoice_no,
        stock_code,
        description,
        quantity,
        invoice_date,
        unit_price,
        customer_id,
        country,
        currency,
        transaction_type,
        product_type,
        is_cancellation,
        is_customer_missing,
        is_description_missing,
        is_zero_price,
        is_negative_quantity,
        is_negative_price,
        source_file,
        source_sheet,
        source_row_number,
        source_checksum,
        pipeline_run_id,
        data_origin
    )
    SELECT
        source_raw_id,
        invoice_no,
        stock_code,
        description,
        quantity,
        invoice_date,
        unit_price,
        customer_id,
        country,
        currency,
        transaction_type,
        product_type,
        is_cancellation,
        is_customer_missing,
        is_description_missing,
        is_zero_price,
        is_negative_quantity,
        is_negative_price,
        source_file,
        source_sheet,
        source_row_number,
        source_checksum,
        :run_id,
        data_origin
    FROM silver.v_retail_transformation
    ON CONFLICT (source_raw_id) DO NOTHING
""")


def run_pipeline():
    engine = get_engine()
    run_id = None
    records_read = 0
    loaded = 0
    rejected = 0
    skipped = 0

    try:
        run_id = start_run("retail_silver_transformation")

        logger.info("Starting retail Silver transformation.")

        with engine.begin() as connection:
            connection.execute(text(
                "SET TRANSACTION ISOLATION LEVEL REPEATABLE READ"
            ))

            records_read = connection.execute(text("""
                SELECT COUNT(*)
                FROM bronze.raw_retail_transactions
            """)).scalar_one()

            rejected = connection.execute(text("""
                SELECT COUNT(*)
                FROM bronze.raw_retail_transactions
                WHERE silver.validate_retail_record(
                    invoice_no,
                    stock_code,
                    quantity,
                    invoice_date,
                    unit_price,
                    customer_id,
                    country
                ) IS NOT NULL
            """)).scalar_one()

            logger.info("Routing invalid records to quarantine.")

            quarantine_result = connection.execute(
                QUARANTINE_QUERY,
                {"run_id": run_id}
            )

            logger.info(
                f"New quarantine entries: {quarantine_result.rowcount:,}"
            )

            logger.info("Loading valid records into Silver.")

            result = connection.execute(
                LOAD_QUERY,
                {"run_id": run_id}
            )

            inserted = result.rowcount
            skipped = records_read - rejected - inserted

            if skipped < 0 or inserted < 0:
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

        print("\nRETAIL SILVER TRANSFORMATION SUMMARY")
        print("-" * 65)
        print(f"Records read: {records_read:,}")
        print(f"Records loaded: {loaded:,}")
        print(f"Records rejected: {rejected:,}")
        print(f"Records skipped: {skipped:,}")
        print("Retail Silver transformation completed successfully.")

    except Exception as error:
        if run_id is not None:
            finish_run(
                run_id,
                status="failed",
                records_read=records_read,
                records_loaded=loaded,
                error_message=str(error)
            )

        logger.exception("Retail Silver transformation failed.")
        raise

    finally:
        engine.dispose()


if __name__ == "__main__":
    run_pipeline()
