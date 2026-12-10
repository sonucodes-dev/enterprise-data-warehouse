{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'dim_finance_account') }}
)

SELECT *
FROM source_data
