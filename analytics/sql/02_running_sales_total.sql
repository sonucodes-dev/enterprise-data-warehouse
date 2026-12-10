SELECT
    year_month,
    gross_sales,
    SUM(gross_sales) OVER (
        ORDER BY year_month
        ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
    ) AS cumulative_sales,
    ROUND(
        AVG(gross_sales) OVER (
            ORDER BY year_month
            ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
        ), 2
    ) AS rolling_3_month_average
FROM marts.mart_sales_monthly
ORDER BY year_month;
