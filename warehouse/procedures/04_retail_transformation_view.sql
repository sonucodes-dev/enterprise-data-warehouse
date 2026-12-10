BEGIN;

CREATE OR REPLACE VIEW silver.v_retail_transformation AS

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
),

typed AS (
    SELECT
        raw_id AS source_raw_id,
        TRIM(invoice_no) AS invoice_no,
        TRIM(stock_code) AS stock_code,
        NULLIF(TRIM(description), '') AS description,
        quantity::INTEGER AS quantity,
        invoice_date::TIMESTAMP AS invoice_date,
        unit_price::NUMERIC AS unit_price,
        NULLIF(TRIM(customer_id), '')::INTEGER AS customer_id,
        TRIM(country) AS country,
        'GBP'::CHAR(3) AS currency,
        source_file,
        source_sheet,
        source_row_number,
        source_checksum,
        data_origin
    FROM validated
    WHERE rejection_code IS NULL
)

SELECT
    t.*,

    silver.classify_retail_transaction(
        invoice_no,
        stock_code,
        quantity,
        unit_price
    ) AS transaction_type,

    silver.classify_retail_product(
        stock_code
    ) AS product_type,

    UPPER(invoice_no) LIKE 'C%' AS is_cancellation,

    customer_id IS NULL AS is_customer_missing,

    description IS NULL AS is_description_missing,

    unit_price = 0 AS is_zero_price,

    quantity < 0 AS is_negative_quantity,

    unit_price < 0 AS is_negative_price,

    quantity * unit_price AS line_amount

FROM typed t;

COMMIT;

SELECT
    COUNT(*) AS valid_records,
    ROUND(SUM(line_amount), 2) AS net_value_gbp,
    COUNT(*) FILTER (
        WHERE is_customer_missing
    ) AS missing_customers,
    COUNT(*) FILTER (
        WHERE is_description_missing
    ) AS missing_descriptions,
    COUNT(*) FILTER (
        WHERE is_cancellation
    ) AS cancellations
FROM silver.v_retail_transformation;