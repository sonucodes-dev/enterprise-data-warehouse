WITH ranked AS (
    SELECT
        stock_code,
        product_description,
        gross_sales,
        ROW_NUMBER() OVER (
            ORDER BY gross_sales DESC, stock_code
        ) AS product_rank,
        SUM(gross_sales) OVER () AS total_sales,
        SUM(gross_sales) OVER (
            ORDER BY gross_sales DESC, stock_code
            ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW
        ) AS cumulative_sales
    FROM marts.mart_sales_product
)
SELECT *,
    ROUND(
        100.0 * gross_sales / NULLIF(total_sales, 0), 4
    ) AS sales_share_pct,
    ROUND(
        100.0 * cumulative_sales / NULLIF(total_sales, 0), 2
    ) AS cumulative_share_pct
FROM ranked
ORDER BY product_rank;
