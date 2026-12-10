SELECT SUM(gross_sales) FROM {{ ref('mart_sales_daily') }} HAVING SUM(gross_sales) IS DISTINCT FROM 20108995.40
