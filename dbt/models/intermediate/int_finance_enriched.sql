{{ config(materialized='view') }}

SELECT f.*, d.full_date, d.year_month,
    a.account_code, a.transaction_type,
    a.department, a.account_type,
    w.warehouse_id, w.city AS warehouse_city,
    CASE WHEN a.account_type = 'INCOME'
        THEN f.amount ELSE 0 END AS income_amount,
    CASE WHEN a.account_type = 'EXPENSE'
        THEN f.amount ELSE 0 END AS expense_amount
FROM {{ ref('stg_fact_finance') }} f
JOIN {{ ref('stg_dim_date') }} d USING (date_key)
JOIN {{ ref('stg_dim_finance_account') }} a
    USING (finance_account_key)
JOIN {{ ref('stg_dim_warehouse') }} w USING (warehouse_key)
