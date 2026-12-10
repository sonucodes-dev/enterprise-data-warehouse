from sqlalchemy import text


def quote_identifier(name):
    return '"' + name.replace('"', '""') + '"'


def build_insert_query(dataset):
    schema, table = dataset["target_table"].split(".")

    if schema != "bronze":
        raise ValueError(f"Invalid target schema: {schema}")

    target = (
        f"{quote_identifier(schema)}."
        f"{quote_identifier(table)}"
    )

    columns = dataset["columns"] + [
        "source_file",
        "source_row_number",
        "source_checksum",
        "batch_id"
    ]

    column_sql = ", ".join(
        quote_identifier(column)
        for column in columns
    )

    parameter_sql = ", ".join(
        f":{column}" for column in columns
    )

    return text(
        f"INSERT INTO {target} ({column_sql}) "
        f"VALUES ({parameter_sql}) "
        "ON CONFLICT (source_checksum, source_row_number) "
        "DO NOTHING"
    )


def load_synthetic_batch(connection, dataset, batch, batch_id):
    if not batch:
        return 0

    query = build_insert_query(dataset)

    records = []

    for record in batch:
        records.append({
            **record,
            "source_file": dataset["file_path"],
            "source_checksum": dataset["sha256"],
            "batch_id": batch_id
        })

    result = connection.execute(query, records)

    return result.rowcount


if __name__ == "__main__":
    from src.validation.synthetic_manifest_validator import (
        load_synthetic_manifest
    )

    manifest = load_synthetic_manifest()

    print("SYNTHETIC BATCH LOADER TEST")
    print("-" * 65)

    for name, dataset in manifest["datasets"].items():
        query = build_insert_query(dataset)

        print(f"{name:<25} INSERT query generated")

    print("-" * 65)
    print(f"Supported datasets: {len(manifest['datasets'])}")
    print("Synthetic batch loader test completed successfully.")
