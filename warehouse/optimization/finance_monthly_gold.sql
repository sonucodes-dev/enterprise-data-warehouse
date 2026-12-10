SELECT
    d.year_month,
    SUM(f.signed_amount) AS net_ledger_amount
FROM gold.fact_finance f
JOIN gold.dim_date d USING (date_key)
GROUP BY d.year_month
ORDER BY d.year_month;
