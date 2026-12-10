SELECT SUM(shipping_cost_gbp) FROM {{ ref('int_shipments_enriched') }} HAVING SUM(shipping_cost_gbp) IS DISTINCT FROM 4288329.26
