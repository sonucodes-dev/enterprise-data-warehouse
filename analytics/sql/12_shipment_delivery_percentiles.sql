SELECT
    shipment_category,
    COUNT(*) AS completed_shipments,
    ROUND(AVG(delivery_duration_hours), 2)
        AS average_hours,
    ROUND(
        PERCENTILE_CONT(0.50) WITHIN GROUP (
            ORDER BY delivery_duration_hours
        )::NUMERIC, 2
    ) AS median_hours,
    ROUND(
        PERCENTILE_CONT(0.90) WITHIN GROUP (
            ORDER BY delivery_duration_hours
        )::NUMERIC, 2
    ) AS p90_hours,
    ROUND(
        PERCENTILE_CONT(0.95) WITHIN GROUP (
            ORDER BY delivery_duration_hours
        )::NUMERIC, 2
    ) AS p95_hours
FROM marts.int_shipments_enriched
GROUP BY shipment_category
ORDER BY shipment_category;
