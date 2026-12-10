SELECT * FROM {{ ref('int_procurement_enriched') }} WHERE received_quantity IS DISTINCT FROM accepted_quantity + rejected_quantity
