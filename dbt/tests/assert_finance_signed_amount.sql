SELECT * FROM {{ ref('int_finance_enriched') }} WHERE signed_amount IS DISTINCT FROM income_amount - expense_amount
