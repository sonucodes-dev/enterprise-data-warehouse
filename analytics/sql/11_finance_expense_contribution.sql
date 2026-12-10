SELECT
    department,
    transaction_type,
    expense_amount,
    ROUND(
        100.0 * expense_amount
        / NULLIF(SUM(expense_amount) OVER (), 0), 2
    ) AS expense_share_pct,
    DENSE_RANK() OVER (
        ORDER BY expense_amount DESC
    ) AS expense_rank
FROM marts.mart_finance_department
WHERE account_type = 'EXPENSE'
ORDER BY expense_rank;
