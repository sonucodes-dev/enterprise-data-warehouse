WITH products AS MATERIALIZED (
    SELECT DISTINCT stock_code
    FROM silver.retail_transactions
    WHERE product_type = 'MERCHANDISE'
),

customers AS MATERIALIZED (
    SELECT DISTINCT customer_id
    FROM silver.retail_transactions
    WHERE customer_id IS NOT NULL
),

orders AS MATERIALIZED (
    SELECT DISTINCT invoice_no
    FROM silver.retail_transactions
),

checks AS (

    SELECT 'Inventory product references' AS validation,
        COUNT(*) AS errors
    FROM silver.inventory i
    WHERE NOT EXISTS (
        SELECT 1 FROM products p
        WHERE p.stock_code = i.normalized_stock_code
    )

    UNION ALL

    SELECT 'Inventory warehouse references', COUNT(*)
    FROM silver.inventory i
    LEFT JOIN silver.warehouses w
        ON i.warehouse_id = w.warehouse_id
    WHERE w.warehouse_id IS NULL

    UNION ALL

    SELECT 'Opening inventory product references', COUNT(*)
    FROM silver.opening_inventory i
    WHERE NOT EXISTS (
        SELECT 1 FROM products p
        WHERE p.stock_code = i.normalized_stock_code
    )

    UNION ALL

    SELECT 'Opening inventory warehouse references', COUNT(*)
    FROM silver.opening_inventory i
    LEFT JOIN silver.warehouses w
        ON i.warehouse_id = w.warehouse_id
    WHERE w.warehouse_id IS NULL

    UNION ALL

    SELECT 'Shipment invoice references', COUNT(*)
    FROM silver.shipments s
    WHERE NOT EXISTS (
        SELECT 1 FROM orders o
        WHERE o.invoice_no = s.invoice_no
    )

    UNION ALL

    SELECT 'Shipment customer references', COUNT(*)
    FROM silver.shipments s
    WHERE NOT EXISTS (
        SELECT 1 FROM customers c
        WHERE c.customer_id = s.customer_id
    )

    UNION ALL

    SELECT 'Shipment carrier references', COUNT(*)
    FROM silver.shipments s
    LEFT JOIN silver.carriers c
        ON s.carrier_id = c.carrier_id
    WHERE c.carrier_id IS NULL

    UNION ALL

    SELECT 'Shipment warehouse references', COUNT(*)
    FROM silver.shipments s
    LEFT JOIN silver.warehouses w
        ON s.warehouse_id = w.warehouse_id
    WHERE w.warehouse_id IS NULL

    UNION ALL

    SELECT 'Procurement product references', COUNT(*)
    FROM silver.procurement p
    WHERE NOT EXISTS (
        SELECT 1 FROM products r
        WHERE r.stock_code = p.normalized_stock_code
    )

    UNION ALL

    SELECT 'Procurement supplier references', COUNT(*)
    FROM silver.procurement p
    LEFT JOIN silver.suppliers s
        ON p.supplier_id = s.supplier_id
    WHERE s.supplier_id IS NULL

    UNION ALL

    SELECT 'Procurement warehouse references', COUNT(*)
    FROM silver.procurement p
    LEFT JOIN silver.warehouses w
        ON p.warehouse_id = w.warehouse_id
    WHERE w.warehouse_id IS NULL

    UNION ALL

    SELECT 'Procurement supplier mapping references', COUNT(*)
    FROM silver.procurement p
    LEFT JOIN silver.product_suppliers m
        ON p.normalized_stock_code = m.normalized_stock_code
        AND p.stock_code = m.stock_code
        AND p.supplier_id = m.supplier_id
    WHERE m.stock_code IS NULL
        OR p.supplier_rank IS DISTINCT FROM m.supplier_rank
        OR p.expected_lead_time_days IS DISTINCT FROM m.lead_time_days

    UNION ALL

    SELECT 'Supplier mapping product references', COUNT(*)
    FROM silver.product_suppliers m
    WHERE NOT EXISTS (
        SELECT 1 FROM products p
        WHERE p.stock_code = m.normalized_stock_code
    )

    UNION ALL

    SELECT 'Supplier mapping supplier references', COUNT(*)
    FROM silver.product_suppliers m
    LEFT JOIN silver.suppliers s
        ON m.supplier_id = s.supplier_id
    WHERE s.supplier_id IS NULL

    UNION ALL

    SELECT 'Finance account references', COUNT(*)
    FROM silver.finance f
    LEFT JOIN silver.finance_accounts a
        ON f.transaction_type = a.transaction_type
    WHERE a.transaction_type IS NULL
        OR f.account_code IS DISTINCT FROM a.account_code
        OR f.department IS DISTINCT FROM a.department
        OR f.account_type IS DISTINCT FROM a.account_type

    UNION ALL

    SELECT 'Finance warehouse references', COUNT(*)
    FROM silver.finance f
    LEFT JOIN silver.warehouses w
        ON f.warehouse_id = w.warehouse_id
    WHERE f.warehouse_id IS NOT NULL
        AND w.warehouse_id IS NULL

    UNION ALL

    SELECT 'Finance shipment expense reconciliation', COUNT(*)
    FROM silver.finance f
    FULL OUTER JOIN (
        SELECT shipment_id, shipping_cost_gbp, warehouse_id
        FROM silver.shipments
        WHERE event_type = 'DELIVERED'
    ) s
        ON f.reference_id = s.shipment_id
        AND f.reference_type = 'SHIPMENT'
    WHERE (
        f.reference_type = 'SHIPMENT'
        OR s.shipment_id IS NOT NULL
    )
    AND (
        f.transaction_id IS NULL
        OR s.shipment_id IS NULL
        OR f.amount IS DISTINCT FROM s.shipping_cost_gbp
        OR f.warehouse_id IS DISTINCT FROM s.warehouse_id
        OR f.transaction_type IS DISTINCT FROM 'SHIPPING_EXPENSE'
    )

    UNION ALL

    SELECT 'Finance inventory loss reconciliation', COUNT(*)
    FROM silver.finance f
    FULL OUTER JOIN (
        SELECT movement_id, quantity_change, unit_cost, warehouse_id
        FROM silver.inventory
        WHERE movement_type = 'DAMAGE'
    ) i
        ON f.reference_id = i.movement_id
        AND f.reference_type = 'INVENTORY'
    WHERE (
        f.reference_type = 'INVENTORY'
        OR i.movement_id IS NOT NULL
    )
    AND (
        f.transaction_id IS NULL
        OR i.movement_id IS NULL
        OR f.amount IS DISTINCT FROM
            ROUND(ABS(i.quantity_change) * i.unit_cost, 2)
        OR f.warehouse_id IS DISTINCT FROM i.warehouse_id
        OR f.transaction_type IS DISTINCT FROM 'INVENTORY_LOSS'
    )

    UNION ALL

    SELECT 'Duplicate linked finance references', COUNT(*)
    FROM (
        SELECT reference_type, reference_id
        FROM silver.finance
        WHERE reference_type IN ('SHIPMENT', 'INVENTORY')
        GROUP BY reference_type, reference_id
        HAVING COUNT(*) > 1
    ) duplicates

)

SELECT
    validation,
    errors,
    CASE WHEN errors = 0 THEN 'PASSED'
         ELSE 'FAILED'
    END AS status
FROM checks

UNION ALL

SELECT
    'TOTAL ERRORS',
    SUM(errors),
    CASE WHEN SUM(errors) = 0 THEN 'PASSED'
         ELSE 'FAILED'
    END
FROM checks;