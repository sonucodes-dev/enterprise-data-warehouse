{{ config(materialized='table') }}

SELECT *
FROM {{ ref('int_inventory_balance') }}
