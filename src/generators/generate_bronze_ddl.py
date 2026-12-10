from pathlib import Path

from src.validation.synthetic_manifest_validator import (
    load_synthetic_manifest
)

ROOT = Path(__file__).resolve().parents[2]


def quote_identifier(name):
    return '"' + name.replace('"', '""') + '"'


def generate_bronze_ddl():
    manifest = load_synthetic_manifest()

    statements = ["BEGIN;"]

    print("SYNTHETIC BRONZE TABLE DEFINITIONS")
    print("-" * 65)

    for name, dataset in manifest["datasets"].items():
        schema, table = dataset["target_table"].split(".")

        if schema != "bronze":
            raise ValueError(f"Invalid target schema: {schema}")

        target = (
            f"{quote_identifier(schema)}."
            f"{quote_identifier(table)}"
        )

        columns = [
            "raw_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY"
        ]

        for column in dataset["columns"]:
            if column == "data_origin":
                columns.append(
                    "data_origin TEXT NOT NULL DEFAULT 'synthetic'"
                )
            else:
                columns.append(
                    f"{quote_identifier(column)} TEXT"
                )

        columns.extend([
            "source_file TEXT NOT NULL",
            "source_row_number BIGINT NOT NULL",
            "source_checksum TEXT NOT NULL",
            "batch_id UUID NOT NULL",
            "ingested_at TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP",
            "UNIQUE (source_checksum, source_row_number)",
            "CHECK (data_origin = 'synthetic')"
        ])

        definition = ",\n    ".join(columns)

        statements.append(
            f"CREATE TABLE IF NOT EXISTS {target} (\n"
            f"    {definition}\n"
            f");"
        )

        print(
            f"{dataset['target_table']:<40} "
            f"{len(dataset['columns']):>3} source columns"
        )

    statements.append("COMMIT;")

    output = ROOT / "warehouse" / "ddl" / "04_create_synthetic_bronze_tables.sql"

    output.write_text(
        "\n\n".join(statements) + "\n",
        encoding="utf-8"
    )

    print("-" * 65)
    print(f"Table definitions generated: {len(manifest['datasets'])}")
    print(f"DDL file: {output}")
    print("Synthetic Bronze DDL generation completed.")


if __name__ == "__main__":
    generate_bronze_ddl()
