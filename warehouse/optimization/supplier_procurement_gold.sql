SELECT
    supplier_key,
    COUNT(*) AS purchase_orders,
    SUM(ordered_value) AS ordered_value,
    SUM(outstanding_value) AS outstanding_value
FROM gold.fact_procurement
GROUP BY supplier_key
ORDER BY supplier_key;
