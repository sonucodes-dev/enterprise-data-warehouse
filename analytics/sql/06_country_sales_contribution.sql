SELECT
    country_name,
    gross_sales,
    sales_orders,
    known_customers,
    average_order_value,
    DENSE_RANK() OVER (
        ORDER BY gross_sales DESC
    ) AS country_rank,
    ROUND(
        100.0 * gross_sales
        / NULLIF(SUM(gross_sales) OVER (), 0), 2
    ) AS global_sales_share_pct
FROM marts.mart_sales_country
ORDER BY country_rank;
