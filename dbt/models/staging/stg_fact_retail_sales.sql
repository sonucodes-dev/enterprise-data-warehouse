{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'fact_retail_sales') }}
)

SELECT *
FROM source_data
