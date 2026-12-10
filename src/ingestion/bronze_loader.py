from sqlalchemy import text


INSERT_QUERY = text("""
    INSERT INTO bronze.raw_retail_transactions (
        invoice_no,
        stock_code,
        description,
        quantity,
        invoice_date,
        unit_price,
        customer_id,
        country,
        source_file,
        source_sheet,
        source_row_number,
        source_checksum,
        batch_id
    )
    VALUES (
        :invoice_no,
        :stock_code,
        :description,
        :quantity,
        :invoice_date,
        :unit_price,
        :customer_id,
        :country,
        :source_file,
        :source_sheet,
        :source_row_number,
        :source_checksum,
        :batch_id
    )
    ON CONFLICT (
        source_checksum,
        source_sheet,
        source_row_number
    ) DO NOTHING
""")


def load_batch(connection, batch, source_file, checksum, batch_id):
    records = []

    for row in batch:
        record = {
            key: str(value) if value is not None else None
            for key, value in row.items()
        }

        record["source_row_number"] = row["source_row_number"]
        record["source_file"] = source_file
        record["source_checksum"] = checksum
        record["batch_id"] = batch_id

        records.append(record)

    if not records:
        return 0

    result = connection.execute(INSERT_QUERY, records)

    return result.rowcount
