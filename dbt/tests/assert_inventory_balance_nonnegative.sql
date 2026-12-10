SELECT * FROM {{ ref('int_inventory_balance') }} WHERE closing_quantity < 0
