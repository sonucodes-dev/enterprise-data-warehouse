CREATE TABLE IF NOT EXISTS bronze.raw_retail_transactions (
    raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    invoice_no TEXT,
    stock_code TEXT,
    description TEXT,
    quantity TEXT,
    invoice_date TEXT,
    unit_price TEXT,
    customer_id TEXT,
    country TEXT,

    source_file TEXT NOT NULL,
    source_sheet TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    source_checksum TEXT NOT NULL,
    batch_id UUID NOT NULL,

    data_origin TEXT NOT NULL DEFAULT 'real',
    ingested_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT uq_retail_source_row UNIQUE (
        source_checksum,
        source_sheet,
        source_row_number
    ),

    CONSTRAINT chk_retail_origin CHECK (data_origin = 'real')
);
