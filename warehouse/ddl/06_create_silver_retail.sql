BEGIN;

CREATE TABLE IF NOT EXISTS silver.retail_transactions (
    retail_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_raw_id BIGINT NOT NULL UNIQUE
        REFERENCES bronze.raw_retail_transactions(raw_id),

    invoice_no TEXT NOT NULL,
    stock_code TEXT NOT NULL,
    description TEXT,
    quantity INTEGER NOT NULL,
    invoice_date TIMESTAMP NOT NULL,
    unit_price NUMERIC NOT NULL,
    customer_id INTEGER,
    country TEXT NOT NULL,
    currency CHAR(3) NOT NULL DEFAULT 'GBP',

    transaction_type TEXT NOT NULL,
    product_type TEXT NOT NULL,

    is_cancellation BOOLEAN NOT NULL,
    is_customer_missing BOOLEAN NOT NULL,
    is_description_missing BOOLEAN NOT NULL,
    is_zero_price BOOLEAN NOT NULL,
    is_negative_quantity BOOLEAN NOT NULL,
    is_negative_price BOOLEAN NOT NULL,

    line_amount NUMERIC GENERATED ALWAYS AS (
        quantity * unit_price
    ) STORED,

    source_file TEXT NOT NULL,
    source_sheet TEXT NOT NULL,
    source_row_number BIGINT NOT NULL,
    source_checksum TEXT NOT NULL,

    pipeline_run_id UUID NOT NULL
        REFERENCES audit.pipeline_runs(run_id),

    data_origin TEXT NOT NULL DEFAULT 'real',
    transformed_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT chk_retail_transaction_type
        CHECK (
            transaction_type IN (
                'SALE',
                'CANCELLATION',
                'INVENTORY_ADJUSTMENT',
                'FINANCIAL_ADJUSTMENT',
                'ZERO_VALUE',
                'OTHER'
            )
        ),

    CONSTRAINT chk_retail_product_type
        CHECK (
            product_type IN (
                'MERCHANDISE',
                'SHIPPING',
                'DISCOUNT',
                'SERVICE',
                'FINANCIAL',
                'OTHER'
            )
        ),

    CONSTRAINT chk_retail_currency
        CHECK (currency = 'GBP'),

    CONSTRAINT chk_retail_origin
        CHECK (data_origin = 'real')
);

COMMIT;