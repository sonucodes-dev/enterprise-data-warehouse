{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'fact_finance') }}
)

SELECT *
FROM source_data
