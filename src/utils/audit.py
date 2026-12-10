from uuid import uuid4

from sqlalchemy import text

from src.utils.database import get_engine


def start_run(pipeline_name):
    run_id = str(uuid4())
    engine = get_engine()

    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    INSERT INTO audit.pipeline_runs
                        (run_id, pipeline_name, status)
                    VALUES
                        (:run_id, :pipeline_name, 'running')
                """),
                {
                    "run_id": run_id,
                    "pipeline_name": pipeline_name
                }
            )

        return run_id

    finally:
        engine.dispose()


def finish_run(
    run_id,
    status,
    records_read=0,
    records_loaded=0,
    records_rejected=0,
    records_skipped=0,
    error_message=None
):
    engine = get_engine()

    try:
        with engine.begin() as connection:
            connection.execute(
                text("""
                    UPDATE audit.pipeline_runs
                    SET status = :status,
                        completed_at = CURRENT_TIMESTAMP,
                        records_read = :records_read,
                        records_loaded = :records_loaded,
                        records_rejected = :records_rejected,
                        records_skipped = :records_skipped,
                        error_message = :error_message
                    WHERE run_id = :run_id
                """),
                {
                    "run_id": run_id,
                    "status": status,
                    "records_read": records_read,
                    "records_loaded": records_loaded,
                    "records_rejected": records_rejected,
                    "records_skipped": records_skipped,
                    "error_message": error_message
                }
            )
    finally:
        engine.dispose()
