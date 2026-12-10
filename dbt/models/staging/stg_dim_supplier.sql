{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'dim_supplier') }}
)

SELECT *
FROM source_data
