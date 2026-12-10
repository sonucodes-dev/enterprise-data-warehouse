{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'fact_opening_inventory') }}
)

SELECT *
FROM source_data
