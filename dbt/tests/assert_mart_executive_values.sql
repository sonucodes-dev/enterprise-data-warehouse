SELECT * FROM {{ ref('mart_executive_kpis') }} WHERE metric_value IS NULL
