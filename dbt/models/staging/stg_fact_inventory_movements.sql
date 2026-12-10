{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'fact_inventory_movements') }}
)

SELECT *
FROM source_data
