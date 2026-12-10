{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'dim_customer') }}
)

SELECT *
FROM source_data
