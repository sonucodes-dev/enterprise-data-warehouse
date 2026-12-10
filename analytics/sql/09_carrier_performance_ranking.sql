SELECT *,
    DENSE_RANK() OVER (
        ORDER BY on_time_rate_pct DESC
    ) AS sla_rank,
    DENSE_RANK() OVER (
        ORDER BY average_shipment_cost
    ) AS cost_rank,
    DENSE_RANK() OVER (
        ORDER BY average_delivery_hours
    ) AS delivery_speed_rank
FROM marts.mart_logistics_carrier
ORDER BY sla_rank, carrier_key;
