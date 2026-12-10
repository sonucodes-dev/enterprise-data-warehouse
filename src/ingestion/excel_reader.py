from openpyxl import load_workbook

from src.utils.config_loader import load_source_config


def read_retail_records(file_path):
    config = load_source_config()

    workbook = load_workbook(
        file_path,
        read_only=True,
        data_only=True
    )

    expected_headers = (
        "Invoice", "StockCode", "Description",
        "Quantity", "InvoiceDate", "Price",
        "Customer ID", "Country"
    )

    try:
        for sheet_name in config["worksheets"]:
            sheet = workbook[sheet_name]
            rows = sheet.iter_rows(values_only=True)

            headers = next(rows)

            if headers != expected_headers:
                raise ValueError(
                    f"Unexpected columns in {sheet_name}"
                )

            for row_number, row in enumerate(rows, start=2):
                if all(value is None for value in row):
                    continue

                yield {
                    "invoice_no": row[0],
                    "stock_code": row[1],
                    "description": row[2],
                    "quantity": row[3],
                    "invoice_date": row[4],
                    "unit_price": row[5],
                    "customer_id": row[6],
                    "country": row[7],
                    "source_sheet": sheet_name,
                    "source_row_number": row_number
                }

    finally:
        workbook.close()
