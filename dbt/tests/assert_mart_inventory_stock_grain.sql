SELECT warehouse_key, product_key
FROM {{ ref('mart_inventory_stock') }}
GROUP BY warehouse_key, product_key
HAVING COUNT(*) > 1
