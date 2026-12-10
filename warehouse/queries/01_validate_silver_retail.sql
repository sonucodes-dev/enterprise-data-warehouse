WITH validation AS (
    SELECT
        COUNT(*) AS total_records,

        COUNT(*) FILTER (
            WHERE s.source_raw_id IS NULL
            OR v.source_raw_id IS NULL
        ) AS missing_records,

        COUNT(*) FILTER (
            WHERE ROW(
                s.invoice_no,
                s.stock_code,
                s.description,
                s.quantity,
                s.invoice_date,
                s.unit_price,
                s.customer_id,
                s.country,
                s.currency
            ) IS DISTINCT FROM ROW(
                v.invoice_no,
                v.stock_code,
                v.description,
                v.quantity,
                v.invoice_date,
                v.unit_price,
                v.customer_id,
                v.country,
                v.currency
            )
        ) AS attribute_mismatches,

        COUNT(*) FILTER (
            WHERE s.transaction_type IS DISTINCT FROM v.transaction_type
            OR s.product_type IS DISTINCT FROM v.product_type
        ) AS classification_mismatches,

        COUNT(*) FILTER (
            WHERE s.line_amount IS DISTINCT FROM v.line_amount
        ) AS financial_mismatches,

        COUNT(*) FILTER (
            WHERE ROW(
                s.is_cancellation,
                s.is_customer_missing,
                s.is_description_missing,
                s.is_zero_price,
                s.is_negative_quantity,
                s.is_negative_price
            ) IS DISTINCT FROM ROW(
                v.is_cancellation,
                v.is_customer_missing,
                v.is_description_missing,
                v.is_zero_price,
                v.is_negative_quantity,
                v.is_negative_price
            )
        ) AS quality_flag_mismatches,

        COUNT(*) FILTER (
            WHERE ROW(
                s.source_file,
                s.source_sheet,
                s.source_row_number,
                s.source_checksum,
                s.data_origin
            ) IS DISTINCT FROM ROW(
                v.source_file,
                v.source_sheet,
                v.source_row_number,
                v.source_checksum,
                v.data_origin
            )
        ) AS lineage_mismatches,

        COUNT(*) FILTER (
            WHERE a.run_id IS NULL
            OR a.status IS DISTINCT FROM 'success'
            OR a.pipeline_name IS DISTINCT FROM 'retail_silver_transformation'
        ) AS invalid_audit_references

    FROM silver.v_retail_transformation v
    FULL OUTER JOIN silver.retail_transactions s
        ON v.source_raw_id = s.source_raw_id
    LEFT JOIN audit.pipeline_runs a
        ON s.pipeline_run_id = a.run_id
)

SELECT
    key AS validation_metric,
    value AS result,
    CASE
        WHEN key = 'total_records'
            AND value::BIGINT = 1067371 THEN 'PASSED'
        WHEN key <> 'total_records'
            AND value::BIGINT = 0 THEN 'PASSED'
        ELSE 'FAILED'
    END AS status
FROM validation
CROSS JOIN LATERAL jsonb_each_text(to_jsonb(validation))
ORDER BY key;

SELECT
    COUNT(*) AS quarantined_retail_records
FROM quarantine.rejected_records
WHERE source_table = 'bronze.raw_retail_transactions';