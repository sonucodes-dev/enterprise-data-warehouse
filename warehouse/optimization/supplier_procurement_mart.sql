SELECT
    supplier_key,
    purchase_orders,
    ordered_value,
    outstanding_value
FROM marts.mart_procurement_supplier
ORDER BY supplier_key;
