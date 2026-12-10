SELECT warehouse_key, product_key FROM {{ ref('int_inventory_balance') }} GROUP BY warehouse_key, product_key HAVING COUNT(*) > 1
