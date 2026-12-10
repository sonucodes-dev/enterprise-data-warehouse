SELECT
    d.year_month,
    SUM(f.line_amount) AS gross_sales
FROM gold.fact_retail_sales f
JOIN gold.dim_date d USING (date_key)
WHERE f.transaction_type = 'SALE'
GROUP BY d.year_month
ORDER BY d.year_month;
