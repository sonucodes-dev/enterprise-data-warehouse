{{ config(materialized='view') }}

WITH source_data AS (
    SELECT *
    FROM {{ source('gold', 'fact_shipment_events') }}
)

SELECT *
FROM source_data
