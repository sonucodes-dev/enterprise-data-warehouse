BEGIN;

-- =====================================================
-- 1. RETAIL SALES FACT
-- =====================================================

CREATE TABLE IF NOT EXISTS gold.fact_retail_sales (
    sales_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_raw_id BIGINT NOT NULL UNIQUE
        REFERENCES bronze.raw_retail_transactions(raw_id),
    date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    product_key BIGINT NOT NULL REFERENCES gold.dim_product(product_key),
    customer_key BIGINT NOT NULL REFERENCES gold.dim_customer(customer_key),
    country_key BIGINT NOT NULL REFERENCES gold.dim_country(country_key),
    invoice_no TEXT NOT NULL,
    invoice_timestamp TIMESTAMP NOT NULL,
    quantity INTEGER NOT NULL,
    unit_price NUMERIC NOT NULL,
    line_amount NUMERIC NOT NULL,
    transaction_type TEXT NOT NULL,
    product_type TEXT NOT NULL,
    is_cancellation BOOLEAN NOT NULL,
    is_customer_missing BOOLEAN NOT NULL,
    is_description_missing BOOLEAN NOT NULL,
    currency TEXT NOT NULL CHECK (currency = 'GBP'),
    data_origin TEXT NOT NULL CHECK (data_origin = 'real')
);

INSERT INTO gold.fact_retail_sales (
    source_raw_id, date_key, product_key, customer_key,
    country_key, invoice_no, invoice_timestamp,
    quantity, unit_price, line_amount,
    transaction_type, product_type,
    is_cancellation, is_customer_missing,
    is_description_missing, currency, data_origin
)
SELECT
    r.source_raw_id,
    d.date_key,
    p.product_key,
    c.customer_key,
    co.country_key,
    r.invoice_no,
    r.invoice_date,
    r.quantity,
    r.unit_price,
    r.line_amount,
    r.transaction_type,
    r.product_type,
    r.is_cancellation,
    r.is_customer_missing,
    r.is_description_missing,
    r.currency,
    r.data_origin
FROM silver.retail_transactions r
JOIN gold.dim_date d
    ON r.invoice_date::DATE = d.full_date
JOIN gold.dim_product p
    ON r.stock_code = p.stock_code
JOIN gold.dim_customer c
    ON COALESCE(r.customer_id, -1) = c.customer_id
JOIN gold.dim_country co
    ON r.country = co.country_name
ON CONFLICT (source_raw_id) DO NOTHING;


-- =====================================================
-- 2. INVENTORY MOVEMENT FACT
-- =====================================================

CREATE TABLE IF NOT EXISTS gold.fact_inventory_movements (
    inventory_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_raw_id BIGINT NOT NULL UNIQUE
        REFERENCES bronze.raw_inventory(raw_id),
    movement_id TEXT NOT NULL UNIQUE,
    date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    product_key BIGINT NOT NULL REFERENCES gold.dim_product(product_key),
    warehouse_key BIGINT NOT NULL REFERENCES gold.dim_warehouse(warehouse_key),
    movement_type TEXT NOT NULL,
    quantity_change INTEGER NOT NULL,
    unit_cost NUMERIC NOT NULL,
    movement_value NUMERIC NOT NULL,
    currency TEXT NOT NULL CHECK (currency = 'GBP'),
    data_origin TEXT NOT NULL CHECK (data_origin = 'synthetic')
);

INSERT INTO gold.fact_inventory_movements (
    source_raw_id, movement_id, date_key,
    product_key, warehouse_key, movement_type,
    quantity_change, unit_cost, movement_value,
    currency, data_origin
)
SELECT
    i.source_raw_id,
    i.movement_id,
    d.date_key,
    p.product_key,
    w.warehouse_key,
    i.movement_type,
    i.quantity_change,
    i.unit_cost,
    i.quantity_change * i.unit_cost,
    i.currency,
    i.data_origin
FROM silver.inventory i
JOIN gold.dim_date d
    ON i.movement_date = d.full_date
JOIN gold.dim_product p
    ON i.normalized_stock_code = p.stock_code
JOIN gold.dim_warehouse w
    ON i.warehouse_id = w.warehouse_id
ON CONFLICT (source_raw_id) DO NOTHING;


-- =====================================================
-- 3. SHIPMENT EVENT FACT
-- =====================================================

CREATE TABLE IF NOT EXISTS gold.fact_shipment_events (
    shipment_event_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_raw_id BIGINT NOT NULL UNIQUE
        REFERENCES bronze.raw_shipments(raw_id),
    event_id TEXT NOT NULL UNIQUE,
    shipment_id TEXT NOT NULL,
    invoice_no TEXT NOT NULL,
    date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    customer_key BIGINT NOT NULL REFERENCES gold.dim_customer(customer_key),
    warehouse_key BIGINT NOT NULL REFERENCES gold.dim_warehouse(warehouse_key),
    carrier_key BIGINT NOT NULL REFERENCES gold.dim_carrier(carrier_key),
    country_key BIGINT NOT NULL REFERENCES gold.dim_country(country_key),
    event_sequence INTEGER NOT NULL,
    event_type TEXT NOT NULL,
    event_timestamp TIMESTAMP NOT NULL,
    data_origin TEXT NOT NULL CHECK (data_origin = 'synthetic'),
    UNIQUE (shipment_id, event_sequence)
);

INSERT INTO gold.fact_shipment_events (
    source_raw_id, event_id, shipment_id,
    invoice_no, date_key, customer_key,
    warehouse_key, carrier_key, country_key,
    event_sequence, event_type, event_timestamp,
    data_origin
)
SELECT
    s.source_raw_id,
    s.event_id,
    s.shipment_id,
    s.invoice_no,
    d.date_key,
    c.customer_key,
    w.warehouse_key,
    ca.carrier_key,
    co.country_key,
    s.event_sequence,
    s.event_type,
    s.event_timestamp,
    s.data_origin
FROM silver.shipments s
JOIN gold.dim_date d
    ON s.event_timestamp::DATE = d.full_date
JOIN gold.dim_customer c
    ON s.customer_id = c.customer_id
JOIN gold.dim_warehouse w
    ON s.warehouse_id = w.warehouse_id
JOIN gold.dim_carrier ca
    ON s.carrier_id = ca.carrier_id
JOIN gold.dim_country co
    ON s.destination_country = co.country_name
ON CONFLICT (source_raw_id) DO NOTHING;


-- =====================================================
-- 4. COMPLETED SHIPMENT FACT
-- =====================================================

CREATE TABLE IF NOT EXISTS gold.fact_shipments (
    shipment_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_raw_id BIGINT NOT NULL UNIQUE
        REFERENCES bronze.raw_shipments(raw_id),
    shipment_id TEXT NOT NULL UNIQUE,
    invoice_no TEXT NOT NULL,
    created_date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    delivered_date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    customer_key BIGINT NOT NULL REFERENCES gold.dim_customer(customer_key),
    warehouse_key BIGINT NOT NULL REFERENCES gold.dim_warehouse(warehouse_key),
    carrier_key BIGINT NOT NULL REFERENCES gold.dim_carrier(carrier_key),
    country_key BIGINT NOT NULL REFERENCES gold.dim_country(country_key),
    created_at TIMESTAMP NOT NULL,
    delivered_at TIMESTAMP NOT NULL,
    promised_delivery_at TIMESTAMP NOT NULL,
    total_units INTEGER NOT NULL,
    package_count INTEGER NOT NULL,
    total_weight_kg NUMERIC NOT NULL,
    shipping_cost_gbp NUMERIC NOT NULL,
    delivery_duration_hours NUMERIC NOT NULL,
    delay_hours NUMERIC NOT NULL,
    is_on_time BOOLEAN NOT NULL,
    sla_status TEXT NOT NULL,
    currency TEXT NOT NULL CHECK (currency = 'GBP'),
    data_origin TEXT NOT NULL CHECK (data_origin = 'synthetic')
);

INSERT INTO gold.fact_shipments (
    source_raw_id, shipment_id, invoice_no,
    created_date_key, delivered_date_key,
    customer_key, warehouse_key, carrier_key, country_key,
    created_at, delivered_at, promised_delivery_at,
    total_units, package_count, total_weight_kg,
    shipping_cost_gbp, delivery_duration_hours,
    delay_hours, is_on_time, sla_status,
    currency, data_origin
)
SELECT
    s.source_raw_id,
    s.shipment_id,
    s.invoice_no,
    dc.date_key,
    dd.date_key,
    c.customer_key,
    w.warehouse_key,
    ca.carrier_key,
    co.country_key,
    created.event_timestamp,
    s.event_timestamp,
    s.promised_delivery_at,
    s.total_units,
    s.package_count,
    s.total_weight_kg,
    s.shipping_cost_gbp,
    s.delivery_duration_hours,
    s.delay_hours,
    s.is_on_time,
    s.sla_status,
    s.currency,
    s.data_origin
FROM silver.shipments s
JOIN silver.shipments created
    ON s.shipment_id = created.shipment_id
    AND created.event_type = 'CREATED'
JOIN gold.dim_date dc
    ON created.event_timestamp::DATE = dc.full_date
JOIN gold.dim_date dd
    ON s.event_timestamp::DATE = dd.full_date
JOIN gold.dim_customer c
    ON s.customer_id = c.customer_id
JOIN gold.dim_warehouse w
    ON s.warehouse_id = w.warehouse_id
JOIN gold.dim_carrier ca
    ON s.carrier_id = ca.carrier_id
JOIN gold.dim_country co
    ON s.destination_country = co.country_name
WHERE s.event_type = 'DELIVERED'
ON CONFLICT (source_raw_id) DO NOTHING;


-- =====================================================
-- 5. FINANCE FACT
-- =====================================================

CREATE TABLE IF NOT EXISTS gold.fact_finance (
    finance_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_raw_id BIGINT NOT NULL UNIQUE
        REFERENCES bronze.raw_finance(raw_id),
    transaction_id TEXT NOT NULL UNIQUE,
    date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    finance_account_key BIGINT NOT NULL
        REFERENCES gold.dim_finance_account(finance_account_key),
    warehouse_key BIGINT NOT NULL REFERENCES gold.dim_warehouse(warehouse_key),
    reference_type TEXT NOT NULL,
    reference_id TEXT,
    amount NUMERIC NOT NULL,
    signed_amount NUMERIC NOT NULL,
    currency TEXT NOT NULL CHECK (currency = 'GBP'),
    data_origin TEXT NOT NULL CHECK (data_origin = 'synthetic')
);

INSERT INTO gold.fact_finance (
    source_raw_id, transaction_id, date_key,
    finance_account_key, warehouse_key,
    reference_type, reference_id,
    amount, signed_amount, currency, data_origin
)
SELECT
    f.source_raw_id,
    f.transaction_id,
    d.date_key,
    a.finance_account_key,
    w.warehouse_key,
    f.reference_type,
    f.reference_id,
    f.amount,
    f.signed_amount,
    f.currency,
    f.data_origin
FROM silver.finance f
JOIN gold.dim_date d
    ON f.transaction_date = d.full_date
JOIN gold.dim_finance_account a
    ON f.account_code = a.account_code
JOIN gold.dim_warehouse w
    ON COALESCE(f.warehouse_id, '__UNKNOWN__') = w.warehouse_id
ON CONFLICT (source_raw_id) DO NOTHING;


-- =====================================================
-- 6. PROCUREMENT FACT
-- =====================================================

CREATE TABLE IF NOT EXISTS gold.fact_procurement (
    procurement_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source_raw_id BIGINT NOT NULL UNIQUE
        REFERENCES bronze.raw_procurement(raw_id),
    purchase_order_id TEXT NOT NULL UNIQUE,
    order_date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    expected_date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    actual_date_key INTEGER REFERENCES gold.dim_date(date_key),
    product_key BIGINT NOT NULL REFERENCES gold.dim_product(product_key),
    supplier_key BIGINT NOT NULL REFERENCES gold.dim_supplier(supplier_key),
    warehouse_key BIGINT NOT NULL REFERENCES gold.dim_warehouse(warehouse_key),
    original_stock_code TEXT NOT NULL,
    supplier_rank INTEGER NOT NULL,
    order_status TEXT NOT NULL,
    ordered_quantity INTEGER NOT NULL,
    received_quantity INTEGER NOT NULL,
    accepted_quantity INTEGER NOT NULL,
    rejected_quantity INTEGER NOT NULL,
    outstanding_quantity INTEGER NOT NULL,
    unit_cost NUMERIC NOT NULL,
    ordered_value NUMERIC NOT NULL,
    received_value NUMERIC NOT NULL,
    accepted_value NUMERIC NOT NULL,
    rejected_value NUMERIC NOT NULL,
    outstanding_value NUMERIC NOT NULL,
    expected_lead_time_days INTEGER NOT NULL,
    actual_lead_time_days INTEGER,
    delay_days INTEGER,
    is_on_time BOOLEAN,
    rejection_rate NUMERIC,
    fulfillment_rate NUMERIC NOT NULL,
    payment_terms_days INTEGER NOT NULL,
    currency TEXT NOT NULL CHECK (currency = 'GBP'),
    data_origin TEXT NOT NULL CHECK (data_origin = 'synthetic')
);

INSERT INTO gold.fact_procurement (
    source_raw_id, purchase_order_id,
    order_date_key, expected_date_key, actual_date_key,
    product_key, supplier_key, warehouse_key,
    original_stock_code, supplier_rank, order_status,
    ordered_quantity, received_quantity,
    accepted_quantity, rejected_quantity,
    outstanding_quantity, unit_cost,
    ordered_value, received_value, accepted_value,
    rejected_value, outstanding_value,
    expected_lead_time_days, actual_lead_time_days,
    delay_days, is_on_time, rejection_rate,
    fulfillment_rate, payment_terms_days,
    currency, data_origin
)
SELECT
    p.source_raw_id,
    p.purchase_order_id,
    od.date_key,
    ed.date_key,
    ad.date_key,
    pr.product_key,
    su.supplier_key,
    w.warehouse_key,
    p.stock_code,
    p.supplier_rank,
    p.order_status,
    p.ordered_quantity,
    p.received_quantity,
    p.accepted_quantity,
    p.rejected_quantity,
    p.outstanding_quantity,
    p.unit_cost,
    p.ordered_value,
    p.received_value,
    p.accepted_value,
    p.rejected_value,
    p.outstanding_value,
    p.expected_lead_time_days,
    p.actual_lead_time_days,
    p.delay_days,
    p.is_on_time,
    p.rejection_rate,
    p.fulfillment_rate,
    p.payment_terms_days,
    p.currency,
    p.data_origin
FROM silver.procurement p
JOIN gold.dim_date od
    ON p.order_date = od.full_date
JOIN gold.dim_date ed
    ON p.expected_delivery_date = ed.full_date
LEFT JOIN gold.dim_date ad
    ON p.actual_delivery_date = ad.full_date
JOIN gold.dim_product pr
    ON p.normalized_stock_code = pr.stock_code
JOIN gold.dim_supplier su
    ON p.supplier_id = su.supplier_id
JOIN gold.dim_warehouse w
    ON p.warehouse_id = w.warehouse_id
ON CONFLICT (source_raw_id) DO NOTHING;


-- =====================================================
-- 7. OPENING INVENTORY FACT
-- =====================================================

CREATE TABLE IF NOT EXISTS gold.fact_opening_inventory (
    opening_inventory_key BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date_key INTEGER NOT NULL REFERENCES gold.dim_date(date_key),
    product_key BIGINT NOT NULL REFERENCES gold.dim_product(product_key),
    warehouse_key BIGINT NOT NULL REFERENCES gold.dim_warehouse(warehouse_key),
    opening_quantity BIGINT NOT NULL,
    source_record_count BIGINT NOT NULL,
    source_raw_ids BIGINT[] NOT NULL,
    data_origin TEXT NOT NULL CHECK (data_origin = 'synthetic'),
    UNIQUE (date_key, product_key, warehouse_key)
);

INSERT INTO gold.fact_opening_inventory (
    date_key, product_key, warehouse_key,
    opening_quantity, source_record_count,
    source_raw_ids, data_origin
)
SELECT
    d.date_key,
    p.product_key,
    w.warehouse_key,
    i.opening_quantity,
    i.source_record_count,
    i.source_raw_ids,
    i.data_origin
FROM silver.v_opening_inventory_normalized i
JOIN gold.dim_date d
    ON i.snapshot_date = d.full_date
JOIN gold.dim_product p
    ON i.stock_code = p.stock_code
JOIN gold.dim_warehouse w
    ON i.warehouse_id = w.warehouse_id
ON CONFLICT (date_key, product_key, warehouse_key)
DO NOTHING;


-- =====================================================
-- VALIDATE EXPECTED FACT COUNTS BEFORE COMMIT
-- =====================================================

DO $$
BEGIN
    IF (SELECT COUNT(*) FROM gold.fact_retail_sales) <> 1067371
        OR (SELECT COUNT(*) FROM gold.fact_inventory_movements) <> 200000
        OR (SELECT COUNT(*) FROM gold.fact_shipment_events) <> 150000
        OR (SELECT COUNT(*) FROM gold.fact_shipments) <> 30000
        OR (SELECT COUNT(*) FROM gold.fact_finance) <> 100000
        OR (SELECT COUNT(*) FROM gold.fact_procurement) <> 50000
        OR (SELECT COUNT(*) FROM gold.fact_opening_inventory) <> 18498
    THEN
        RAISE EXCEPTION 'Gold fact record count reconciliation failed.';
    END IF;
END;
$$;

COMMIT;


-- =====================================================
-- FACT TABLE SUMMARY
-- =====================================================

SELECT 'fact_retail_sales' AS fact_table, COUNT(*) AS records
FROM gold.fact_retail_sales

UNION ALL
SELECT 'fact_inventory_movements', COUNT(*)
FROM gold.fact_inventory_movements

UNION ALL
SELECT 'fact_shipment_events', COUNT(*)
FROM gold.fact_shipment_events

UNION ALL
SELECT 'fact_shipments', COUNT(*)
FROM gold.fact_shipments

UNION ALL
SELECT 'fact_finance', COUNT(*)
FROM gold.fact_finance

UNION ALL
SELECT 'fact_procurement', COUNT(*)
FROM gold.fact_procurement

UNION ALL
SELECT 'fact_opening_inventory', COUNT(*)
FROM gold.fact_opening_inventory

ORDER BY fact_table;