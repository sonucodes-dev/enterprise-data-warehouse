SELECT
    warehouse_id,
    stock_code,
    product_description,
    opening_quantity,
    inbound_quantity,
    outbound_quantity,
    closing_quantity,
    CASE
        WHEN closing_quantity = 0
            THEN 'OUT_OF_STOCK'
        WHEN closing_quantity <= 5
            THEN 'LOW_STOCK'
        WHEN closing_quantity >= 100
            THEN 'HIGH_STOCK'
        ELSE 'NORMAL'
    END AS stock_status
FROM marts.mart_inventory_stock
ORDER BY closing_quantity, warehouse_id, stock_code;
