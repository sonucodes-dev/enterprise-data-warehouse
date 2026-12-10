SELECT department, transaction_type, account_type
FROM {{ ref('mart_finance_department') }}
GROUP BY department, transaction_type, account_type
HAVING COUNT(*) > 1
