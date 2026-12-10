BEGIN;

CREATE OR REPLACE FUNCTION silver.classify_retail_product(
    p_stock_code TEXT
)
RETURNS TEXT
LANGUAGE SQL
IMMUTABLE
PARALLEL SAFE
AS $$
    SELECT CASE
        WHEN UPPER(TRIM(p_stock_code)) IN (
            'POST', 'DOT', 'C2'
        ) THEN 'SHIPPING'

        WHEN UPPER(TRIM(p_stock_code)) = 'D'
            THEN 'DISCOUNT'

        WHEN UPPER(TRIM(p_stock_code)) IN (
            'BANK CHARGES',
            'ADJUST',
            'ADJUST2',
            'AMAZONFEE',
            'B'
        ) THEN 'FINANCIAL'

        WHEN UPPER(TRIM(p_stock_code)) IN (
            'M', 'S', 'CRUK'
        ) THEN 'SERVICE'

        WHEN TRIM(p_stock_code) ~ '^[0-9]'
            THEN 'MERCHANDISE'

        ELSE 'OTHER'
    END;
$$;

COMMIT;

SELECT
    silver.classify_retail_product(stock_code) AS product_type,
    COUNT(*) AS total_records,
    COUNT(DISTINCT stock_code) AS unique_stock_codes
FROM bronze.raw_retail_transactions
GROUP BY 1
ORDER BY total_records DESC;