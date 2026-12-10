SELECT COUNT(*) FROM {{ ref('mart_executive_kpis') }} HAVING COUNT(*) <> 15
