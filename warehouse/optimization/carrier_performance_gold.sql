SELECT
    carrier_key,
    COUNT(*) AS shipments,
    COUNT(*) FILTER (
        WHERE is_on_time
    ) AS on_time_shipments,
    SUM(shipping_cost_gbp) AS shipping_cost
FROM gold.fact_shipments
GROUP BY carrier_key
ORDER BY carrier_key;
