SELECT SUM(closing_quantity) FROM {{ ref('mart_inventory_warehouse') }} HAVING SUM(closing_quantity) IS DISTINCT FROM 278058
