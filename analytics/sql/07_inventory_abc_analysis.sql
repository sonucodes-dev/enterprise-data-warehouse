WITH product_movement AS (
    SELECT
        product_key,
        stock_code,
        SUM(ABS(quantity_change) * unit_cost)
            AS movement_activity_value
    FROM marts.int_inventory_enriched
    GROUP BY product_key, stock_code
),
ranked AS (
    SELECT *,
        SUM(movement_activity_value) OVER ()
            AS total_activity_value,
        SUM(movement_activity_value) OVER (
            ORDER BY movement_activity_value DESC, product_key
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_activity_value
    FROM product_movement
)
SELECT *,
    ROUND(
        100.0 * cumulative_activity_value
        / NULLIF(total_activity_value, 0), 2
    ) AS cumulative_share_pct,
    CASE
        WHEN (cumulative_activity_value - movement_activity_value)
            / NULLIF(total_activity_value, 0) < 0.80
            THEN 'A'
        WHEN (cumulative_activity_value - movement_activity_value)
            / NULLIF(total_activity_value, 0) < 0.95
            THEN 'B'
        ELSE 'C'
    END AS abc_class
FROM ranked
ORDER BY movement_activity_value DESC;
