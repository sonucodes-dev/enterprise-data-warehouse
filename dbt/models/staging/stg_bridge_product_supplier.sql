{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'bridge_product_supplier') }}
)

SELECT *
FROM source_data
