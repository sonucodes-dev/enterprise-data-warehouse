SELECT
    country_key,
    SUM(line_amount) AS gross_sales
FROM gold.fact_retail_sales
WHERE transaction_type = 'SALE'
GROUP BY country_key
ORDER BY country_key;
