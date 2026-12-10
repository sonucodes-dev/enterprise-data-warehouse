SELECT
    product_key,
    SUM(line_amount) AS gross_sales
FROM gold.fact_retail_sales
WHERE transaction_type = 'SALE'
GROUP BY product_key
ORDER BY product_key;
