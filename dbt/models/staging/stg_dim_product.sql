{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'dim_product') }}
)

SELECT *
FROM source_data
