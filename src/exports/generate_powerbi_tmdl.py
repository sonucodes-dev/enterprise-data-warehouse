from pathlib import Path
import json
import uuid

from sqlalchemy import text
from src.utils.database import get_engine

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "reports/powerbi/semantic_model"

manifest = json.loads(
    (BASE / "semantic_model_manifest.json").read_text(
        encoding="utf-8"
    )
)

OUTPUT = BASE / "tmdl"
OUTPUT.mkdir(parents=True, exist_ok=True)

type_mapping = {
    "bigint": ("int64", "Int64.Type"),
    "integer": ("int64", "Int64.Type"),
    "smallint": ("int64", "Int64.Type"),
    "numeric": ("double", "type number"),
    "double precision": ("double", "type number"),
    "real": ("double", "type number"),
    "boolean": ("boolean", "type logical"),
    "date": ("dateTime", "type date"),
    "timestamp without time zone": (
        "dateTime", "type datetime"
    ),
    "timestamp with time zone": (
        "dateTime", "type datetimezone"
    ),
    "text": ("string", "type text"),
    "character": ("string", "type text"),
    "character varying": ("string", "type text")
}

measure_tables = {
    "sales": "fact_retail_sales",
    "inventory": "fact_inventory_movements",
    "logistics": "fact_shipments",
    "finance": "fact_finance",
    "procurement": "fact_procurement"
}

percentage_measures = {
    "Cancellation Value Rate",
    "Monthly Sales Growth",
    "Capacity Utilization",
    "On Time Delivery Rate",
    "Fulfillment Rate",
    "Supplier Rejection Rate"
}

currency_measures = {
    "Gross Sales",
    "Merchandise Cancellations",
    "Net Merchandise Sales",
    "Net Transaction Value",
    "Average Order Value",
    "Previous Month Sales",
    "Inventory Damage Value",
    "Total Shipping Cost",
    "Average Shipping Cost",
    "Simulated Expenses",
    "Simulated Other Income",
    "Net Ledger Amount",
    "Average Expense",
    "Ordered Value",
    "Accepted Value",
    "Outstanding Value"
}

measures = {}

for domain, table in measure_tables.items():

    path = BASE / "dax" / f"{domain}_measures.dax"

    lines = path.read_text(
        encoding="utf-8"
    ).splitlines()

    parsed = []
    name = None
    formula = []

    for line in lines:

        line = line.strip()

        if not line or line.startswith("//"):
            continue

        if line.endswith("="):

            if name:
                parsed.append(
                    (name, " ".join(formula))
                )

            name = line[:-1].strip()
            formula = []

        else:
            formula.append(line)

    if name:
        parsed.append(
            (name, " ".join(formula))
        )

    measures[table] = parsed

lines = ["createOrReplace", ""]

engine = get_engine()

column_count = 0
measure_count = 0

print("NEXUSDW TMDL MODEL GENERATION")
print("=" * 75)

try:

    with engine.connect() as connection:

        for table_info in manifest["tables"]:

            table = table_info["table"]
            primary_key = table_info["primary_key"]

            database_columns = connection.execute(
                text("""
                    SELECT column_name, data_type
                    FROM information_schema.columns
                    WHERE table_schema = 'gold'
                    AND table_name = :table
                    ORDER BY ordinal_position
                """),
                {"table": table}
            ).mappings().all()

            column_types = {
                row["column_name"]: row["data_type"]
                for row in database_columns
            }

            lines.append(f"\ttable {table}")

            if table == "dim_date":
                lines.append("\t\tdataCategory: Time")

            lines.append("")

            for column in table_info["columns"]:

                pg_type = column_types[column]

                if pg_type not in type_mapping:
                    raise ValueError(
                        f"Unsupported type: {table}.{column}: {pg_type}"
                    )

                tmdl_type, m_type = type_mapping[pg_type]

                lines.extend([
                    f"\t\tcolumn {column}",
                    f"\t\t\tdataType: {tmdl_type}",
                    f"\t\t\tsourceColumn: {column}",
                    "\t\t\tsummarizeBy: none"
                ])

                if column == primary_key:
                    lines.append("\t\t\tisKey")

                if column == "full_date":
                    lines.append(
                        "\t\t\tformatString: yyyy-MM-dd"
                    )

                if (
                    column.endswith("_key")
                    or column.startswith("source_raw")
                ):
                    lines.append("\t\t\tisHidden")

                lines.append("")
                column_count += 1

            for name, formula in measures.get(table, []):

                lines.append(
                    f"\t\tmeasure '{name}' = {formula}"
                )

                if name in percentage_measures:
                    fmt = "0.00%"

                elif name in currency_measures:
                    fmt = "£#,##0.00"

                elif name == "Average Delivery Hours":
                    fmt = "#,##0.00"

                else:
                    fmt = "#,##0"

                lines.append(
                    f"\t\t\tformatString: {fmt}"
                )

                lines.append("")
                measure_count += 1

            csv_path = (
                BASE / "data" / f"{table}.csv"
            ).as_posix()

            transformations = ", ".join(
                '{"' + column + '", '
                + type_mapping[column_types[column]][1]
                + '}'
                for column in table_info["columns"]
            )

            m_query = [
                "let",
                f'    Source = Csv.Document(File.Contents("{csv_path}"),',
                '        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.Csv]),',
                "    Headers = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),",
                "    Typed = Table.TransformColumnTypes(",
                f'        Headers, {{{transformations}}}, "en-GB")',
                "in",
                "    Typed"
            ]

            lines.extend([
                f"\t\tpartition {table} = m",
                "\t\t\tmode: import",
                "\t\t\tsource ="
            ])

            lines.extend(
                "\t\t\t\t" + line
                for line in m_query
            )

            lines.append("")

            print(
                f"{table:<32} "
                f"{len(table_info['columns']):>3} columns | "
                f"{len(measures.get(table, [])):>2} measures"
            )

finally:
    engine.dispose()

for relationship in manifest["relationships"]:

    identity = (
        relationship["from_table"] + "."
        + relationship["from_column"]
        + "->"
        + relationship["to_table"] + "."
        + relationship["to_column"]
    )

    relationship_id = uuid.uuid5(
        uuid.NAMESPACE_URL,
        "nexusdw:" + identity
    )

    lines.extend([
        f"\trelationship {relationship_id}",
        "\t\tfromCardinality: many",
        "\t\ttoCardinality: one",
        "\t\tcrossFilteringBehavior: oneDirection",
        (
            "\t\tfromColumn: "
            + relationship["from_table"] + "."
            + relationship["from_column"]
        ),
        (
            "\t\ttoColumn: "
            + relationship["to_table"] + "."
            + relationship["to_column"]
        )
    ])

    if not relationship["active"]:
        lines.append("\t\tisActive: false")

    lines.append("")

assert measure_count == 40
assert len(manifest["relationships"]) == 25

path = OUTPUT / "nexusdw_model.tmdl"

path.write_text(
    "\n".join(lines),
    encoding="utf-8"
)

print("=" * 75)
print(f"Tables: {len(manifest['tables'])}")
print(f"Columns: {column_count}")
print(f"DAX measures: {measure_count}")
print(f"Relationships: {len(manifest['relationships'])}")
print("Import partitions: 14")
print(f"TMDL script: {path}")
print("TMDL generation completed successfully.")
