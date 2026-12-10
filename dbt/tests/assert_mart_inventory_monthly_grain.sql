SELECT year_month, warehouse_key
FROM {{ ref('mart_inventory_monthly') }}
GROUP BY year_month, warehouse_key
HAVING COUNT(*) > 1
