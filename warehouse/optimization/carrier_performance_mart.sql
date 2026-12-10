SELECT
    carrier_key,
    shipments,
    on_time_shipments,
    shipping_cost
FROM marts.mart_logistics_carrier
ORDER BY carrier_key;
