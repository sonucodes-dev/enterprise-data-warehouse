BEGIN;

-- =====================================================
-- PRODUCT-SUPPLIER BRIDGE TABLE
-- =====================================================

CREATE TABLE IF NOT EXISTS gold.bridge_product_supplier (
    bridge_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,

    source_raw_id BIGINT NOT NULL UNIQUE
        REFERENCES bronze.raw_product_suppliers(raw_id),

    product_key BIGINT NOT NULL
        REFERENCES gold.dim_product(product_key),

    supplier_key BIGINT NOT NULL
        REFERENCES gold.dim_supplier(supplier_key),

    original_stock_code TEXT NOT NULL,
    supplier_rank INTEGER NOT NULL CHECK (supplier_rank > 0),
    is_primary_supplier BOOLEAN NOT NULL,
    lead_time_days INTEGER NOT NULL CHECK (lead_time_days > 0),

    data_origin TEXT NOT NULL
        CHECK (data_origin = 'synthetic'),

    UNIQUE (product_key, supplier_key)
);

INSERT INTO gold.bridge_product_supplier (
    source_raw_id,
    product_key,
    supplier_key,
    original_stock_code,
    supplier_rank,
    is_primary_supplier,
    lead_time_days,
    data_origin
)
SELECT
    m.source_raw_id,
    p.product_key,
    s.supplier_key,
    m.stock_code,
    m.supplier_rank,
    m.is_primary_supplier,
    m.lead_time_days,
    m.data_origin
FROM silver.product_suppliers m
JOIN gold.dim_product p
    ON m.normalized_stock_code = p.stock_code
JOIN gold.dim_supplier s
    ON m.supplier_id = s.supplier_id
ON CONFLICT (source_raw_id) DO NOTHING;


-- =====================================================
-- RETAIL FACT INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_gold_sales_date
ON gold.fact_retail_sales(date_key);

CREATE INDEX IF NOT EXISTS idx_gold_sales_product
ON gold.fact_retail_sales(product_key);

CREATE INDEX IF NOT EXISTS idx_gold_sales_customer
ON gold.fact_retail_sales(customer_key);

CREATE INDEX IF NOT EXISTS idx_gold_sales_country
ON gold.fact_retail_sales(country_key);

CREATE INDEX IF NOT EXISTS idx_gold_sales_invoice
ON gold.fact_retail_sales(invoice_no);

CREATE INDEX IF NOT EXISTS idx_gold_sales_date_product
ON gold.fact_retail_sales(date_key, product_key);

CREATE INDEX IF NOT EXISTS idx_gold_sales_date_country
ON gold.fact_retail_sales(date_key, country_key);

CREATE INDEX IF NOT EXISTS idx_gold_sales_merchandise
ON gold.fact_retail_sales(date_key, product_key)
WHERE transaction_type = 'SALE';


-- =====================================================
-- INVENTORY FACT INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_gold_inventory_date
ON gold.fact_inventory_movements(date_key);

CREATE INDEX IF NOT EXISTS idx_gold_inventory_product
ON gold.fact_inventory_movements(product_key);

CREATE INDEX IF NOT EXISTS idx_gold_inventory_warehouse
ON gold.fact_inventory_movements(warehouse_key);

CREATE INDEX IF NOT EXISTS idx_gold_inventory_stock_history
ON gold.fact_inventory_movements(
    warehouse_key, product_key, date_key
);


-- =====================================================
-- SHIPMENT EVENT INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_gold_events_date
ON gold.fact_shipment_events(date_key);

CREATE INDEX IF NOT EXISTS idx_gold_events_customer
ON gold.fact_shipment_events(customer_key);

CREATE INDEX IF NOT EXISTS idx_gold_events_warehouse
ON gold.fact_shipment_events(warehouse_key);

CREATE INDEX IF NOT EXISTS idx_gold_events_carrier
ON gold.fact_shipment_events(carrier_key);

CREATE INDEX IF NOT EXISTS idx_gold_events_country
ON gold.fact_shipment_events(country_key);

CREATE INDEX IF NOT EXISTS idx_gold_events_invoice
ON gold.fact_shipment_events(invoice_no);


-- =====================================================
-- COMPLETED SHIPMENT INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_gold_shipments_created_date
ON gold.fact_shipments(created_date_key);

CREATE INDEX IF NOT EXISTS idx_gold_shipments_delivered_date
ON gold.fact_shipments(delivered_date_key);

CREATE INDEX IF NOT EXISTS idx_gold_shipments_customer
ON gold.fact_shipments(customer_key);

CREATE INDEX IF NOT EXISTS idx_gold_shipments_warehouse
ON gold.fact_shipments(warehouse_key);

CREATE INDEX IF NOT EXISTS idx_gold_shipments_carrier
ON gold.fact_shipments(carrier_key);

CREATE INDEX IF NOT EXISTS idx_gold_shipments_country
ON gold.fact_shipments(country_key);

CREATE INDEX IF NOT EXISTS idx_gold_shipments_invoice
ON gold.fact_shipments(invoice_no);

CREATE INDEX IF NOT EXISTS idx_gold_shipments_carrier_date
ON gold.fact_shipments(carrier_key, delivered_date_key);

CREATE INDEX IF NOT EXISTS idx_gold_shipments_late
ON gold.fact_shipments(delivered_date_key, carrier_key)
WHERE is_on_time = FALSE;


-- =====================================================
-- FINANCE FACT INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_gold_finance_date
ON gold.fact_finance(date_key);

CREATE INDEX IF NOT EXISTS idx_gold_finance_account
ON gold.fact_finance(finance_account_key);

CREATE INDEX IF NOT EXISTS idx_gold_finance_warehouse
ON gold.fact_finance(warehouse_key);

CREATE INDEX IF NOT EXISTS idx_gold_finance_reference
ON gold.fact_finance(reference_type, reference_id);

CREATE INDEX IF NOT EXISTS idx_gold_finance_date_account
ON gold.fact_finance(date_key, finance_account_key);


-- =====================================================
-- PROCUREMENT FACT INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_gold_procurement_order_date
ON gold.fact_procurement(order_date_key);

CREATE INDEX IF NOT EXISTS idx_gold_procurement_expected_date
ON gold.fact_procurement(expected_date_key);

CREATE INDEX IF NOT EXISTS idx_gold_procurement_actual_date
ON gold.fact_procurement(actual_date_key);

CREATE INDEX IF NOT EXISTS idx_gold_procurement_product
ON gold.fact_procurement(product_key);

CREATE INDEX IF NOT EXISTS idx_gold_procurement_supplier
ON gold.fact_procurement(supplier_key);

CREATE INDEX IF NOT EXISTS idx_gold_procurement_warehouse
ON gold.fact_procurement(warehouse_key);

CREATE INDEX IF NOT EXISTS idx_gold_procurement_supplier_date
ON gold.fact_procurement(supplier_key, order_date_key);

CREATE INDEX IF NOT EXISTS idx_gold_procurement_outstanding
ON gold.fact_procurement(supplier_key, expected_date_key)
WHERE outstanding_quantity > 0;


-- =====================================================
-- OPENING INVENTORY AND BRIDGE INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_gold_opening_warehouse_product
ON gold.fact_opening_inventory(warehouse_key, product_key);

CREATE INDEX IF NOT EXISTS idx_gold_opening_product
ON gold.fact_opening_inventory(product_key);

CREATE INDEX IF NOT EXISTS idx_gold_bridge_supplier
ON gold.bridge_product_supplier(supplier_key);

CREATE INDEX IF NOT EXISTS idx_gold_bridge_primary_supplier
ON gold.bridge_product_supplier(product_key)
WHERE is_primary_supplier = TRUE;


-- =====================================================
-- DIMENSION RELATIONSHIP INDEXES
-- =====================================================

CREATE INDEX IF NOT EXISTS idx_gold_warehouse_country
ON gold.dim_warehouse(country_key);

CREATE INDEX IF NOT EXISTS idx_gold_supplier_country
ON gold.dim_supplier(country_key);


-- =====================================================
-- BRIDGE VALIDATION
-- =====================================================

DO $$
BEGIN
    IF (SELECT COUNT(*) FROM gold.bridge_product_supplier)
        <> 10551
    THEN
        RAISE EXCEPTION 'Product-supplier bridge count mismatch.';
    END IF;
END;
$$;

COMMIT;


-- =====================================================
-- REFRESH POSTGRESQL QUERY PLANNER STATISTICS
-- =====================================================

ANALYZE gold.dim_date;
ANALYZE gold.dim_product;
ANALYZE gold.dim_customer;
ANALYZE gold.dim_country;
ANALYZE gold.dim_warehouse;
ANALYZE gold.dim_supplier;
ANALYZE gold.dim_carrier;
ANALYZE gold.dim_finance_account;

ANALYZE gold.fact_retail_sales;
ANALYZE gold.fact_inventory_movements;
ANALYZE gold.fact_shipment_events;
ANALYZE gold.fact_shipments;
ANALYZE gold.fact_finance;
ANALYZE gold.fact_procurement;
ANALYZE gold.fact_opening_inventory;
ANALYZE gold.bridge_product_supplier;


-- =====================================================
-- BRIDGE SUMMARY
-- =====================================================

SELECT
    COUNT(*) AS bridge_records,
    COUNT(DISTINCT product_key) AS distinct_products,
    COUNT(DISTINCT supplier_key) AS distinct_suppliers,
    COUNT(*) FILTER (
        WHERE is_primary_supplier
    ) AS primary_supplier_records
FROM gold.bridge_product_supplier;


-- Detect multiple source-designated primary suppliers
-- after product normalization.

SELECT
    p.stock_code,
    COUNT(*) AS primary_supplier_count
FROM gold.bridge_product_supplier b
JOIN gold.dim_product p
    ON b.product_key = p.product_key
WHERE b.is_primary_supplier
GROUP BY p.stock_code
HAVING COUNT(*) > 1;


-- =====================================================
-- GOLD STORAGE AND INDEX SUMMARY
-- =====================================================

SELECT
    t.relname AS table_name,
    pg_size_pretty(
        pg_table_size(t.oid)
    ) AS table_size,
    pg_size_pretty(
        pg_indexes_size(t.oid)
    ) AS index_size,
    pg_size_pretty(
        pg_total_relation_size(t.oid)
    ) AS total_size,

    (
        SELECT COUNT(*)
        FROM pg_index i
        WHERE i.indrelid = t.oid
    ) AS indexes

FROM pg_class t
JOIN pg_namespace n
    ON t.relnamespace = n.oid
WHERE n.nspname = 'gold'
    AND t.relkind = 'r'
ORDER BY pg_total_relation_size(t.oid) DESC;


SELECT
    COUNT(*) AS gold_tables,
    pg_size_pretty(
        SUM(pg_table_size(t.oid))::BIGINT
    ) AS table_storage,
    pg_size_pretty(
        SUM(pg_indexes_size(t.oid))::BIGINT
    ) AS index_storage,
    pg_size_pretty(
        SUM(pg_total_relation_size(t.oid))::BIGINT
    ) AS total_gold_storage
FROM pg_class t
JOIN pg_namespace n
    ON t.relnamespace = n.oid
WHERE n.nspname = 'gold'
    AND t.relkind = 'r';