WITH monthly AS (
    SELECT year_month, gross_sales,
        net_merchandise_sales,
        LAG(gross_sales) OVER (
            ORDER BY year_month
        ) AS previous_month_sales
    FROM marts.mart_sales_monthly
)
SELECT *,
    ROUND(
        100.0 * (gross_sales - previous_month_sales)
        / NULLIF(previous_month_sales, 0), 2
    ) AS mom_growth_pct
FROM monthly
ORDER BY year_month;
