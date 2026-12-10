from sqlalchemy import text

from src.utils.database import get_engine
from src.validation.source_validator import validate_source
from src.ingestion.excel_reader import read_retail_records

file_path = validate_source()
engine = get_engine()

columns = [
    "invoice_no",
    "stock_code",
    "description",
    "quantity",
    "invoice_date",
    "unit_price",
    "customer_id",
    "country",
    "source_sheet",
    "source_row_number"
]

query = text("""
    SELECT
        invoice_no,
        stock_code,
        description,
        quantity,
        invoice_date,
        unit_price,
        customer_id,
        country,
        source_sheet,
        source_row_number
    FROM bronze.raw_retail_transactions
    ORDER BY source_sheet, source_row_number
""")

count = 0
mismatches = 0
sheet_counts = {}

print("HISTORICAL RETAIL CONTENT RECONCILIATION")
print("-" * 70)

try:
    with engine.connect() as connection:
        result = connection.execution_options(
            stream_results=True,
            max_row_buffer=5000
        ).execute(query)

        source_records = read_retail_records(file_path)

        try:
            for source, stored in zip(
                source_records,
                result.mappings(),
                strict=True
            ):
                normalized = {
                    key: str(value) if value is not None else None
                    for key, value in source.items()
                }

                normalized["source_row_number"] = int(
                    source["source_row_number"]
                )

                if any(
                    normalized[column] != stored[column]
                    for column in columns
                ):
                    mismatches += 1

                count += 1

                sheet = source["source_sheet"]

                sheet_counts[sheet] = (
                    sheet_counts.get(sheet, 0) + 1
                )

                if count % 100000 == 0:
                    print(f"Records compared: {count:,}")

        finally:
            result.close()
            source_records.close()

    print("\nWORKSHEET RECONCILIATION")
    print("-" * 70)

    for sheet, records in sheet_counts.items():
        print(f"{sheet:<25}: {records:,}")

    print("-" * 70)
    print(f"Total records compared: {count:,}")
    print(f"Total content mismatches: {mismatches}")

    if count != 1067371 or mismatches:
        raise ValueError("Historical retail reconciliation failed.")

    print("All historical retail content checks passed.")

finally:
    engine.dispose()
