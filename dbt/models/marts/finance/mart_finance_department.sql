{{ config(materialized='table') }}

SELECT
    department,
    transaction_type,
    account_type,
    COUNT(*) AS transaction_count,
    SUM(income_amount) AS income_amount,
    SUM(expense_amount) AS expense_amount,
    SUM(signed_amount) AS net_ledger_amount,
    'synthetic'::TEXT AS data_origin
FROM {{ ref('int_finance_enriched') }}
GROUP BY department, transaction_type, account_type
