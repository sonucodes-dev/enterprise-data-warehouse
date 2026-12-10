BEGIN;

CREATE OR REPLACE FUNCTION silver.validate_retail_record(
    p_invoice_no TEXT,
    p_stock_code TEXT,
    p_quantity TEXT,
    p_invoice_date TEXT,
    p_unit_price TEXT,
    p_customer_id TEXT,
    p_country TEXT
)
RETURNS TEXT
LANGUAGE SQL
STABLE
PARALLEL SAFE
AS $$
    SELECT CASE
        WHEN NULLIF(TRIM(p_invoice_no), '') IS NULL
            THEN 'MISSING_INVOICE'

        WHEN NULLIF(TRIM(p_stock_code), '') IS NULL
            THEN 'MISSING_STOCK_CODE'

        WHEN p_quantity IS NULL
            OR NOT pg_input_is_valid(p_quantity, 'integer')
            THEN 'INVALID_QUANTITY'

        WHEN p_invoice_date IS NULL
            OR NOT pg_input_is_valid(p_invoice_date, 'timestamp')
            THEN 'INVALID_INVOICE_DATE'

        WHEN p_unit_price IS NULL
            OR NOT pg_input_is_valid(p_unit_price, 'numeric')
            OR LOWER(TRIM(p_unit_price)) IN (
                'nan', 'infinity', '+infinity', '-infinity',
                'inf', '+inf', '-inf'
            )
            THEN 'INVALID_UNIT_PRICE'

        WHEN NULLIF(TRIM(p_customer_id), '') IS NOT NULL
            AND NOT pg_input_is_valid(p_customer_id, 'integer')
            THEN 'INVALID_CUSTOMER_ID'

        WHEN NULLIF(TRIM(p_country), '') IS NULL
            THEN 'MISSING_COUNTRY'

        ELSE NULL
    END;
$$;

COMMIT;

WITH validation AS (
    SELECT silver.validate_retail_record(
        invoice_no,
        stock_code,
        quantity,
        invoice_date,
        unit_price,
        customer_id,
        country
    ) AS rejection_code
    FROM bronze.raw_retail_transactions
)
SELECT
    COALESCE(rejection_code, 'VALID') AS validation_status,
    COUNT(*) AS total_records
FROM validation
GROUP BY 1
ORDER BY total_records DESC;