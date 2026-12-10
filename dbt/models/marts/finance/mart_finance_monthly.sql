{{ config(materialized='table') }}

SELECT
    year_month,
    COUNT(*) AS transaction_count,
    SUM(income_amount) AS simulated_other_income,
    SUM(expense_amount) AS simulated_expenses,
    SUM(signed_amount) AS net_ledger_amount,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_finance_enriched') }}
GROUP BY year_month
