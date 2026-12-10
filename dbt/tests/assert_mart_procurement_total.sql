SELECT SUM(purchase_orders) FROM {{ ref('mart_procurement_monthly') }} HAVING SUM(purchase_orders) IS DISTINCT FROM 50000
