BEGIN;

CREATE OR REPLACE FUNCTION silver.classify_retail_transaction(
    p_invoice_no TEXT,
    p_stock_code TEXT,
    p_quantity INTEGER,
    p_unit_price NUMERIC
)
RETURNS TEXT
LANGUAGE SQL
IMMUTABLE
PARALLEL SAFE
AS $$
    SELECT CASE
        WHEN UPPER(TRIM(p_invoice_no)) LIKE 'A%'
            OR p_unit_price < 0
            OR silver.classify_retail_product(p_stock_code) = 'FINANCIAL'
            THEN 'FINANCIAL_ADJUSTMENT'

        WHEN UPPER(TRIM(p_invoice_no)) LIKE 'C%'
            THEN 'CANCELLATION'

        WHEN p_quantity < 0
            AND silver.classify_retail_product(p_stock_code) = 'MERCHANDISE'
            THEN 'INVENTORY_ADJUSTMENT'

        WHEN p_quantity = 0 OR p_unit_price = 0
            THEN 'ZERO_VALUE'

        WHEN p_quantity > 0 AND p_unit_price > 0
            AND silver.classify_retail_product(p_stock_code) = 'MERCHANDISE'
            THEN 'SALE'

        ELSE 'OTHER'
    END;
$$;

COMMIT;

SELECT
    silver.classify_retail_transaction(
        invoice_no,
        stock_code,
        quantity::INTEGER,
        unit_price::NUMERIC
    ) AS transaction_type,
    COUNT(*) AS total_records,
    ROUND(
        SUM(quantity::INTEGER * unit_price::NUMERIC),
        2
    ) AS net_value_gbp
FROM bronze.raw_retail_transactions
GROUP BY 1
ORDER BY total_records DESC;