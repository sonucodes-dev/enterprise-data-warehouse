SELECT SUM(shipments) FROM {{ ref('mart_logistics_monthly') }} HAVING SUM(shipments) IS DISTINCT FROM 30000
