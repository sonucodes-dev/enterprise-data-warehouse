BEGIN;

ALTER TABLE silver.inventory
ADD COLUMN IF NOT EXISTS normalized_stock_code TEXT
GENERATED ALWAYS AS (TRIM(stock_code)) STORED;


CREATE INDEX IF NOT EXISTS idx_inventory_normalized_stock_code
ON silver.inventory(normalized_stock_code);


ALTER TABLE silver.opening_inventory
ADD COLUMN IF NOT EXISTS normalized_stock_code TEXT
GENERATED ALWAYS AS (TRIM(stock_code)) STORED;


CREATE INDEX IF NOT EXISTS idx_opening_inventory_normalized_stock_code
ON silver.opening_inventory(normalized_stock_code);


ALTER TABLE silver.procurement
ADD COLUMN IF NOT EXISTS normalized_stock_code TEXT
GENERATED ALWAYS AS (TRIM(stock_code)) STORED;


CREATE INDEX IF NOT EXISTS idx_procurement_normalized_stock_code
ON silver.procurement(normalized_stock_code);


ALTER TABLE silver.product_suppliers
ADD COLUMN IF NOT EXISTS normalized_stock_code TEXT
GENERATED ALWAYS AS (TRIM(stock_code)) STORED;


CREATE INDEX IF NOT EXISTS idx_product_suppliers_normalized_stock_code
ON silver.product_suppliers(normalized_stock_code);


CREATE OR REPLACE VIEW silver.v_opening_inventory_normalized AS
SELECT
    warehouse_id,
    normalized_stock_code AS stock_code,
    snapshot_date,
    SUM(opening_quantity) AS opening_quantity,
    COUNT(*) AS source_record_count,
    ARRAY_AGG(source_raw_id ORDER BY source_raw_id) AS source_raw_ids,
    data_origin
FROM silver.opening_inventory
GROUP BY
    warehouse_id,
    normalized_stock_code,
    snapshot_date,
    data_origin;

COMMIT;
