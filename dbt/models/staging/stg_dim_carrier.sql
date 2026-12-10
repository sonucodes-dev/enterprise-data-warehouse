{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'dim_carrier') }}
)

SELECT *
FROM source_data
