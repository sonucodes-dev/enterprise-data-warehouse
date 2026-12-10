SELECT SUM(line_amount) FROM {{ ref('int_retail_enriched') }} HAVING SUM(line_amount) IS DISTINCT FROM 19287250.568
