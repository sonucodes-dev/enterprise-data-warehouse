BEGIN;

CREATE TABLE IF NOT EXISTS quarantine.rejected_records (
    rejection_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_table TEXT NOT NULL,
    source_raw_id BIGINT NOT NULL,
    source_checksum TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    pipeline_run_id UUID NOT NULL
        REFERENCES audit.pipeline_runs(run_id),
    rejection_code TEXT NOT NULL,
    rejection_reason TEXT NOT NULL,
    raw_payload JSONB NOT NULL,
    data_origin TEXT NOT NULL,
    rejected_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_rejected_record
        UNIQUE (
            source_table,
            source_raw_id,
            rejection_code
        ),

    CONSTRAINT chk_quarantine_data_origin
        CHECK (data_origin IN ('real', 'synthetic')),

    CONSTRAINT chk_quarantine_payload
        CHECK (jsonb_typeof(raw_payload) = 'object')
);

CREATE INDEX IF NOT EXISTS idx_quarantine_source_table
    ON quarantine.rejected_records(source_table);

CREATE INDEX IF NOT EXISTS idx_quarantine_pipeline_run
    ON quarantine.rejected_records(pipeline_run_id);

CREATE INDEX IF NOT EXISTS idx_quarantine_rejection_code
    ON quarantine.rejected_records(rejection_code);

COMMIT;
