{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'dim_warehouse') }}
)

SELECT *
FROM source_data
