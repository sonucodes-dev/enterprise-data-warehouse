SELECT SUM(net_ledger_amount) FROM {{ ref('mart_finance_monthly') }} HAVING SUM(net_ledger_amount) IS DISTINCT FROM -46405492.03
