from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]

DBT = ROOT / "dbt"
STAGING = DBT / "models/staging"

STAGING.mkdir(parents=True, exist_ok=True)

sources = yaml.safe_load(
    (DBT / "models/sources.yml").read_text(
        encoding="utf-8"
    )
)

tables = sources["sources"][0]["tables"]

models = []

print("NEXUSDW DBT STAGING MODEL GENERATION")
print("-" * 70)

for table in tables:

    source_name = table["name"]
    model_name = f"stg_{source_name}"

    primary_key = table["columns"][0]["name"]

    sql = (
        "{{ config(materialized='view') }}\n\n"
        "WITH source_data AS (\n"
        "    SELECT *\n"
        f"    FROM {{{{ source('gold', '{source_name}') }}}}\n"
        ")\n\n"
        "SELECT *\n"
        "FROM source_data\n"
    )

    (STAGING / f"{model_name}.sql").write_text(
        sql,
        encoding="utf-8"
    )

    columns = [
        {
            "name": primary_key,
            "description": "Unique dimensional warehouse key",
            "data_tests": [
                "not_null",
                "unique"
            ]
        }
    ]

    if source_name.startswith(("fact_", "bridge_")):

        origin = (
            "real"
            if source_name == "fact_retail_sales"
            else "synthetic"
        )

        columns.append({
            "name": "data_origin",
            "description": "Historical or simulated data classification",
            "data_tests": [
                "not_null",
                {
                    "accepted_values": {
                        "arguments": {
                            "values": [origin]
                        }
                    }
                }
            ]
        })

    models.append({
        "name": model_name,
        "description": table["description"],
        "columns": columns
    })

    print(f"Created: {model_name}")

schema = {
    "version": 2,
    "models": models
}

(STAGING / "staging.yml").write_text(
    yaml.safe_dump(
        schema,
        sort_keys=False
    ),
    encoding="utf-8"
)

test_count = sum(
    len(column["data_tests"])
    for model in models
    for column in model["columns"]
)

print("-" * 70)
print(f"Staging models generated: {len(models)}")
print(f"Staging tests generated: {test_count}")
print(f"Existing source tests: {len(tables) * 2}")
print(f"Total dbt tests: {test_count + len(tables) * 2}")
print("Staging model generation completed.")
