from pathlib import Path
from decimal import Decimal
from datetime import date, datetime
import hashlib
import json
import shutil
import csv

import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]

EXPORT = ROOT / "data/exports"
MANIFEST = EXPORT / "export_manifest.json"

POWERBI = ROOT / "reports/powerbi/data"
WEB = ROOT / "apps/web/public/data"

POWERBI.mkdir(parents=True, exist_ok=True)
WEB.mkdir(parents=True, exist_ok=True)

(WEB / "parquet").mkdir(exist_ok=True)
(WEB / "json").mkdir(exist_ok=True)

manifest = json.loads(
    MANIFEST.read_text(encoding="utf-8")
)

def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()

def canonical(value):

    if value is None:
        return None

    if isinstance(value, bool):
        return str(value).lower()

    if isinstance(value, (date, datetime)):
        return value.isoformat()

    if isinstance(value, (int, float, Decimal)):
        number = Decimal(str(value))

        if number.is_nan():
            return None

        return str(number.normalize())

    return str(value)

def equivalent(expected, actual, csv_format=False):

    if expected is None:
        return actual is None or (
            csv_format and actual == ""
        )

    if isinstance(expected, bool):
        return str(actual).lower() == str(expected).lower()

    if isinstance(expected, (int, float, Decimal)):
        try:
            return Decimal(str(expected)) == Decimal(str(actual))
        except Exception:
            return False

    return canonical(expected) == canonical(actual)

validated_files = 0
validated_rows = 0
validated_cells = 0
catalog = []

print("NEXUSDW EXPORT INTEGRITY VALIDATION")
print("=" * 85)

if manifest["dataset_count"] != 28:
    raise ValueError("Unexpected dataset count")

for dataset in manifest["datasets"]:

    name = dataset["dataset"]
    expected_rows = dataset["records"]
    columns = dataset["columns"]

    paths = {}

    # Verify manifest metadata.

    for format_name, info in dataset["files"].items():

        path = ROOT / info["path"]

        if not path.is_file():
            raise FileNotFoundError(path)

        if path.stat().st_size != info["size_bytes"]:
            raise ValueError(f"File size mismatch: {path.name}")

        if checksum(path) != info["sha256"]:
            raise ValueError(f"Checksum mismatch: {path.name}")

        paths[format_name] = path
        validated_files += 1

    # Load all three formats independently.

    parquet = pq.read_table(paths["parquet"])

    if parquet.column_names != columns:
        raise ValueError(f"Parquet schema mismatch: {name}")

    parquet_records = parquet.to_pylist()

    with paths["csv"].open(
        "r", encoding="utf-8", newline=""
    ) as file:

        reader = csv.DictReader(file)

        if reader.fieldnames != columns:
            raise ValueError(f"CSV schema mismatch: {name}")

        csv_records = list(reader)

    json_records = json.loads(
        paths["json"].read_text(encoding="utf-8")
    )

    if not (
        len(parquet_records)
        == len(csv_records)
        == len(json_records)
        == expected_rows
    ):
        raise ValueError(f"Record count mismatch: {name}")

    # Compare every exported cell against Parquet.

    for index, (p, c, j) in enumerate(
        zip(parquet_records, csv_records, json_records),
        start=1
    ):

        if list(j.keys()) != columns:
            raise ValueError(f"JSON schema mismatch: {name}")

        for column in columns:

            if not equivalent(
                p[column], c[column], csv_format=True
            ):
                raise ValueError(
                    f"CSV content mismatch: {name}, "
                    f"row {index}, column {column}"
                )

            if not equivalent(p[column], j[column]):
                raise ValueError(
                    f"JSON content mismatch: {name}, "
                    f"row {index}, column {column}"
                )

            validated_cells += 2

    validated_rows += expected_rows

    catalog.append({
        "name": name,
        "records": expected_rows,
        "columns": columns,
        "data_origins": dataset["data_origins"],
        "parquet": {
            "url": f"data/parquet/{name}.parquet",
            "size_bytes": dataset["files"]["parquet"]["size_bytes"],
            "sha256": dataset["files"]["parquet"]["sha256"]
        },
        "json": {
            "url": f"data/json/{name}.json",
            "size_bytes": dataset["files"]["json"]["size_bytes"],
            "sha256": dataset["files"]["json"]["sha256"]
        }
    })

    print(
        f"{name:<42} "
        f"{expected_rows:>8,} rows | PASSED"
    )

# Executive KPI regression validation.

kpis = json.loads(
    (EXPORT / "json/mart_executive_kpis.json")
        .read_text(encoding="utf-8")
)

actual = {
    row["metric_name"]: (
        Decimal(str(row["metric_value"])),
        row["data_origin"]
    )
    for row in kpis
}

expected = {
    "retail_gross_sales": ("20108995.40", "real"),
    "retail_known_customers": ("5852", "real"),
    "retail_net_merchandise_sales": ("19382476.01", "real"),
    "retail_net_transaction_value": ("19287250.568", "real"),
    "retail_sales_orders": ("39516", "real"),
    "finance_other_income": ("1128843.66", "synthetic"),
    "finance_simulated_expenses": ("47534335.69", "synthetic"),
    "inventory_capacity_utilization": ("75.15", "synthetic"),
    "inventory_closing_units": ("278058", "synthetic"),
    "logistics_completed_shipments": ("30000", "synthetic"),
    "logistics_on_time_rate": ("54.56", "synthetic"),
    "logistics_shipping_cost": ("4288329.26", "synthetic"),
    "procurement_ordered_value": ("321750837.49", "synthetic"),
    "procurement_outstanding_value": ("31930066.85", "synthetic"),
    "procurement_purchase_orders": ("50000", "synthetic")
}

if len(kpis) != len(expected) or set(actual) != set(expected):
    raise ValueError("Executive KPI names mismatch")

for name, (value, origin) in expected.items():

    if actual[name] != (Decimal(value), origin):
        raise ValueError(f"Executive KPI mismatch: {name}")

print("-" * 85)
print("Executive KPI regression tests: 15/15 PASSED")

if validated_files != 84:
    raise ValueError("Unexpected validated file count")

if validated_rows != manifest["total_exported_rows"]:
    raise ValueError("Manifest total row count mismatch")

# Publish validated files to consumer directories.

for dataset in manifest["datasets"]:

    name = dataset["dataset"]

    csv_source = EXPORT / "csv" / f"{name}.csv"
    parquet_source = EXPORT / "parquet" / f"{name}.parquet"
    json_source = EXPORT / "json" / f"{name}.json"

    destinations = [
        (csv_source, POWERBI / csv_source.name),
        (parquet_source, WEB / "parquet" / parquet_source.name),
        (json_source, WEB / "json" / json_source.name)
    ]

    for source, destination in destinations:

        shutil.copy2(source, destination)

        if checksum(source) != checksum(destination):
            raise ValueError(
                f"Publication checksum mismatch: {destination}"
            )

web_catalog = {
    "project": "NexusDW",
    "version": "1.0.0",
    "generated_at_utc": manifest["generated_at_utc"],
    "historical_data_start": manifest["historical_data_start"],
    "historical_data_end": manifest["historical_data_end"],
    "currency": "GBP",
    "data_notice": manifest["data_notice"],
    "dataset_count": len(catalog),
    "datasets": catalog
}

(WEB / "catalog.json").write_text(
    json.dumps(web_catalog, indent=2),
    encoding="utf-8"
)

shutil.copy2(
    MANIFEST,
    POWERBI / "export_manifest.json"
)

quality_report = {
    "datasets_validated": len(catalog),
    "files_validated": validated_files,
    "analytical_rows_validated": validated_rows,
    "cross_format_cell_comparisons": validated_cells,
    "executive_kpis_validated": len(expected),
    "powerbi_csv_files": len(catalog),
    "web_parquet_files": len(catalog),
    "web_json_files": len(catalog),
    "status": "PASSED"
}

quality_path = (
    ROOT / "reports/data_quality/export_validation.json"
)

quality_path.parent.mkdir(
    parents=True, exist_ok=True
)

quality_path.write_text(
    json.dumps(quality_report, indent=2),
    encoding="utf-8"
)

print("=" * 85)

for key, value in quality_report.items():

    if isinstance(value, int):
        value = f"{value:,}"

    print(f"{key:<35}: {value}")

print()
print("Power BI data: reports/powerbi/data")
print("Web data: apps/web/public/data")
print("Web catalog: apps/web/public/data/catalog.json")
print("Export integrity validation completed.")
