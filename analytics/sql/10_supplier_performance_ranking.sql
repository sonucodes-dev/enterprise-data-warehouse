SELECT *,
    DENSE_RANK() OVER (
        ORDER BY on_time_rate_pct DESC NULLS LAST
    ) AS on_time_rank,
    DENSE_RANK() OVER (
        ORDER BY rejection_rate_pct ASC NULLS LAST
    ) AS quality_rank,
    DENSE_RANK() OVER (
        ORDER BY average_lead_time_days ASC NULLS LAST
    ) AS lead_time_rank
FROM marts.mart_procurement_supplier
ORDER BY on_time_rank, supplier_key;
