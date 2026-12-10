SELECT SUM(closing_quantity) FROM {{ ref('int_inventory_balance') }} HAVING SUM(closing_quantity) IS DISTINCT FROM 278058
