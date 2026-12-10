WITH checks AS (

    SELECT
        'Retail record count' AS metric,
        (SELECT COUNT(*) FROM silver.retail_transactions)::NUMERIC AS expected,
        (SELECT COUNT(*) FROM gold.fact_retail_sales)::NUMERIC AS actual

    UNION ALL

    SELECT 'Retail net transaction value',
        (SELECT SUM(line_amount) FROM silver.retail_transactions),
        (SELECT SUM(line_amount) FROM gold.fact_retail_sales)

    UNION ALL

    SELECT 'Retail merchandise sales value',
        (SELECT SUM(line_amount)
         FROM silver.retail_transactions
         WHERE transaction_type = 'SALE'),
        (SELECT SUM(line_amount)
         FROM gold.fact_retail_sales
         WHERE transaction_type = 'SALE')

    UNION ALL

    SELECT 'Retail cancellation records',
        (SELECT COUNT(*) FROM silver.retail_transactions
         WHERE is_cancellation),
        (SELECT COUNT(*) FROM gold.fact_retail_sales
         WHERE is_cancellation)

    UNION ALL

    SELECT 'Unknown customer records',
        (SELECT COUNT(*) FROM silver.retail_transactions
         WHERE customer_id IS NULL),
        (SELECT COUNT(*) FROM gold.fact_retail_sales
         WHERE customer_key = 0)

    UNION ALL

    SELECT 'Inventory movement records',
        (SELECT COUNT(*) FROM silver.inventory),
        (SELECT COUNT(*) FROM gold.fact_inventory_movements)

    UNION ALL

    SELECT 'Inventory net quantity change',
        (SELECT SUM(quantity_change) FROM silver.inventory),
        (SELECT SUM(quantity_change)
         FROM gold.fact_inventory_movements)

    UNION ALL

    SELECT 'Inventory net movement value',
        (SELECT SUM(quantity_change * unit_cost)
         FROM silver.inventory),
        (SELECT SUM(movement_value)
         FROM gold.fact_inventory_movements)

    UNION ALL

    SELECT 'Opening inventory quantity',
        (SELECT SUM(opening_quantity)
         FROM silver.opening_inventory),
        (SELECT SUM(opening_quantity)
         FROM gold.fact_opening_inventory)

    UNION ALL

    SELECT 'Opening inventory source records',
        (SELECT COUNT(*) FROM silver.opening_inventory),
        (SELECT SUM(source_record_count)
         FROM gold.fact_opening_inventory)

    UNION ALL

    SELECT 'Normalized opening inventory records',
        (SELECT COUNT(*)
         FROM silver.v_opening_inventory_normalized),
        (SELECT COUNT(*)
         FROM gold.fact_opening_inventory)

    UNION ALL

    SELECT 'Closing inventory quantity',
        (
            (SELECT SUM(opening_quantity)
             FROM silver.opening_inventory)
            +
            (SELECT SUM(quantity_change)
             FROM silver.inventory)
        ),
        (
            (SELECT SUM(opening_quantity)
             FROM gold.fact_opening_inventory)
            +
            (SELECT SUM(quantity_change)
             FROM gold.fact_inventory_movements)
        )

    UNION ALL

    SELECT 'Shipment event records',
        (SELECT COUNT(*) FROM silver.shipments),
        (SELECT COUNT(*) FROM gold.fact_shipment_events)

    UNION ALL

    SELECT 'Completed shipments',
        (SELECT COUNT(*) FROM silver.shipments
         WHERE event_type = 'DELIVERED'),
        (SELECT COUNT(*) FROM gold.fact_shipments)

    UNION ALL

    SELECT 'Shipment shipping cost',
        (SELECT SUM(shipping_cost_gbp)
         FROM silver.shipments
         WHERE event_type = 'DELIVERED'),
        (SELECT SUM(shipping_cost_gbp)
         FROM gold.fact_shipments)

    UNION ALL

    SELECT 'Shipment total units',
        (SELECT SUM(total_units)
         FROM silver.shipments
         WHERE event_type = 'DELIVERED'),
        (SELECT SUM(total_units)
         FROM gold.fact_shipments)

    UNION ALL

    SELECT 'On-time shipments',
        (SELECT COUNT(*) FROM silver.shipments
         WHERE event_type = 'DELIVERED' AND is_on_time),
        (SELECT COUNT(*) FROM gold.fact_shipments
         WHERE is_on_time)

    UNION ALL

    SELECT 'Finance transaction records',
        (SELECT COUNT(*) FROM silver.finance),
        (SELECT COUNT(*) FROM gold.fact_finance)

    UNION ALL

    SELECT 'Finance absolute transaction value',
        (SELECT SUM(amount) FROM silver.finance),
        (SELECT SUM(amount) FROM gold.fact_finance)

    UNION ALL

    SELECT 'Finance signed transaction value',
        (SELECT SUM(signed_amount) FROM silver.finance),
        (SELECT SUM(signed_amount) FROM gold.fact_finance)

    UNION ALL

    SELECT 'Finance shipping expense',
        (SELECT SUM(shipping_cost_gbp)
         FROM gold.fact_shipments),
        (
            SELECT SUM(f.amount)
            FROM gold.fact_finance f
            JOIN gold.dim_finance_account a
                USING (finance_account_key)
            WHERE a.transaction_type = 'SHIPPING_EXPENSE'
        )

    UNION ALL

    SELECT 'Finance inventory damage expense',
        (
            SELECT SUM(ABS(quantity_change) * unit_cost)
            FROM gold.fact_inventory_movements
            WHERE movement_type = 'DAMAGE'
        ),
        (
            SELECT SUM(f.amount)
            FROM gold.fact_finance f
            JOIN gold.dim_finance_account a
                USING (finance_account_key)
            WHERE a.transaction_type = 'INVENTORY_LOSS'
        )

    UNION ALL

    SELECT 'Procurement records',
        (SELECT COUNT(*) FROM silver.procurement),
        (SELECT COUNT(*) FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement ordered quantity',
        (SELECT SUM(ordered_quantity)
         FROM silver.procurement),
        (SELECT SUM(ordered_quantity)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement received quantity',
        (SELECT SUM(received_quantity)
         FROM silver.procurement),
        (SELECT SUM(received_quantity)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement accepted quantity',
        (SELECT SUM(accepted_quantity)
         FROM silver.procurement),
        (SELECT SUM(accepted_quantity)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement rejected quantity',
        (SELECT SUM(rejected_quantity)
         FROM silver.procurement),
        (SELECT SUM(rejected_quantity)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement outstanding quantity',
        (SELECT SUM(outstanding_quantity)
         FROM silver.procurement),
        (SELECT SUM(outstanding_quantity)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement ordered value',
        (SELECT SUM(ordered_value)
         FROM silver.procurement),
        (SELECT SUM(ordered_value)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement received value',
        (SELECT SUM(received_value)
         FROM silver.procurement),
        (SELECT SUM(received_value)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement accepted value',
        (SELECT SUM(accepted_value)
         FROM silver.procurement),
        (SELECT SUM(accepted_value)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Procurement outstanding value',
        (SELECT SUM(outstanding_value)
         FROM silver.procurement),
        (SELECT SUM(outstanding_value)
         FROM gold.fact_procurement)

    UNION ALL

    SELECT 'Product-supplier bridge records',
        (SELECT COUNT(*) FROM silver.product_suppliers),
        (SELECT COUNT(*) FROM gold.bridge_product_supplier)

    UNION ALL

    SELECT 'Bridge distinct normalized products',
        (SELECT COUNT(DISTINCT normalized_stock_code)
         FROM silver.product_suppliers),
        (SELECT COUNT(DISTINCT product_key)
         FROM gold.bridge_product_supplier)

    UNION ALL

    SELECT 'Source primary supplier records',
        (SELECT COUNT(*) FROM silver.product_suppliers
         WHERE is_primary_supplier),
        (SELECT COUNT(*) FROM gold.bridge_product_supplier
         WHERE is_primary_supplier)

    UNION ALL

    SELECT 'Invalid shipment lifecycle counts',
        0,
        (
            SELECT COUNT(*)
            FROM (
                SELECT shipment_id
                FROM gold.fact_shipment_events
                GROUP BY shipment_id
                HAVING COUNT(*) <> 5
            ) invalid
        )

    UNION ALL

    SELECT 'Invalid procurement supplier mappings',
        0,
        (
            SELECT COUNT(*)
            FROM gold.fact_procurement p
            LEFT JOIN gold.bridge_product_supplier b
                ON p.product_key = b.product_key
                AND p.supplier_key = b.supplier_key
                AND p.original_stock_code = b.original_stock_code
            WHERE b.bridge_key IS NULL
                OR p.supplier_rank IS DISTINCT FROM b.supplier_rank
                OR p.expected_lead_time_days
                    IS DISTINCT FROM b.lead_time_days
        )

    UNION ALL

    SELECT 'Invalid retail monetary calculations',
        0,
        (
            SELECT COUNT(*)
            FROM gold.fact_retail_sales
            WHERE line_amount IS DISTINCT FROM quantity * unit_price
        )

)

SELECT
    metric,
    expected,
    actual,
    CASE
        WHEN expected IS NOT DISTINCT FROM actual
             AND expected IS NOT NULL
        THEN 'PASSED'
        ELSE 'FAILED'
    END AS status
FROM checks

UNION ALL

SELECT
    'TOTAL FAILED CHECKS',
    0,
    COUNT(*) FILTER (
        WHERE expected IS DISTINCT FROM actual
           OR expected IS NULL
    ),
    CASE
        WHEN COUNT(*) FILTER (
            WHERE expected IS DISTINCT FROM actual
               OR expected IS NULL
        ) = 0
        THEN 'PASSED'
        ELSE 'FAILED'
    END
FROM checks;


-- GOLD FOREIGN KEY CONSTRAINT SUMMARY

SELECT
    COUNT(*) AS foreign_key_constraints,
    COUNT(*) FILTER (
        WHERE c.convalidated
    ) AS validated_constraints,
    COUNT(*) FILTER (
        WHERE NOT c.convalidated
    ) AS unvalidated_constraints
FROM pg_constraint c
JOIN pg_namespace n
    ON c.connamespace = n.oid
WHERE n.nspname = 'gold'
    AND c.contype = 'f';