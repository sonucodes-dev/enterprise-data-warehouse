from pathlib import Path
from datetime import datetime, timezone
from decimal import Decimal
import hashlib
import json

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from sqlalchemy import text
from src.utils.database import get_engine

ROOT = Path(__file__).resolve().parents[2]
EXPORT = ROOT / "data/exports"

CSV_DIR = EXPORT / "csv"
PARQUET_DIR = EXPORT / "parquet"
JSON_DIR = EXPORT / "json"

for directory in [CSV_DIR, PARQUET_DIR, JSON_DIR]:
    directory.mkdir(parents=True, exist_ok=True)

tables = {
    "mart_sales_daily": ["full_date"],
    "mart_sales_monthly": ["year_month"],
    "mart_sales_product": ["product_key"],
    "mart_sales_country": ["country_key"],
    "mart_inventory_stock": ["warehouse_key", "product_key"],
    "mart_inventory_warehouse": ["warehouse_key"],
    "mart_inventory_monthly": ["year_month", "warehouse_key"],
    "mart_logistics_monthly": ["year_month"],
    "mart_logistics_carrier": ["carrier_key"],
    "mart_logistics_country": ["country_key"],
    "mart_finance_monthly": ["year_month"],
    "mart_finance_department": ["department", "transaction_type", "account_type"],
    "mart_procurement_monthly": ["year_month"],
    "mart_procurement_supplier": ["supplier_key"],
    "mart_procurement_status": ["order_status"],
    "mart_executive_kpis": ["metric_name"]
}

def checksum(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()

def json_value(value):

    if value is None or pd.isna(value):
        return None

    if isinstance(value, Decimal):
        return str(value)

    if hasattr(value, "isoformat"):
        return value.isoformat()

    if hasattr(value, "item"):
        return value.item()

    return value

def file_metadata(path):
    return {
        "path": path.relative_to(ROOT).as_posix(),
        "size_bytes": path.stat().st_size,
        "sha256": checksum(path)
    }

def export_dataset(name, frame, source, expected_rows):

    if len(frame) != expected_rows:
        raise ValueError(f"Source row count mismatch: {name}")

    if frame.empty:
        raise ValueError(f"Empty dataset: {name}")

    csv_path = CSV_DIR / f"{name}.csv"
    parquet_path = PARQUET_DIR / f"{name}.parquet"
    json_path = JSON_DIR / f"{name}.json"

    # CSV for Power BI and portable reporting.

    frame.to_csv(
        csv_path,
        index=False,
        encoding="utf-8"
    )

    # Parquet preserves numeric and date types.

    arrow_table = pa.Table.from_pandas(
        frame,
        preserve_index=False
    )

    pq.write_table(
        arrow_table,
        parquet_path,
        compression="zstd"
    )

    # JSON uses strings for exact decimal values.

    records = [
        {
            column: json_value(value)
            for column, value in record.items()
        }
        for record in frame.to_dict(orient="records")
    ]

    json_path.write_text(
        json.dumps(
            records,
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":")
        ),
        encoding="utf-8"
    )

    # Verify exported record counts and Parquet content.

    csv_rows = len(pd.read_csv(csv_path))

    parquet_rows = pq.ParquetFile(
        parquet_path
    ).metadata.num_rows

    json_rows = len(
        json.loads(json_path.read_text(encoding="utf-8"))
    )

    if not (
        csv_rows == parquet_rows
        == json_rows == expected_rows
    ):
        raise ValueError(f"Export row count mismatch: {name}")

    restored = pq.read_table(parquet_path)

    if not restored.equals(arrow_table):
        raise ValueError(f"Parquet content mismatch: {name}")

    origins = (
        sorted(
            frame["data_origin"].dropna().unique().tolist()
        )
        if "data_origin" in frame.columns
        else []
    )

    metadata = {
        "dataset": name,
        "source": source,
        "records": expected_rows,
        "columns": frame.columns.tolist(),
        "data_origins": origins,
        "parquet_schema": [
            {
                "name": field.name,
                "type": str(field.type)
            }
            for field in arrow_table.schema
        ],
        "files": {
            "csv": file_metadata(csv_path),
            "parquet": file_metadata(parquet_path),
            "json": file_metadata(json_path)
        },
        "validation_status": "PASSED"
    }

    print(
        f"{name:<32} "
        f"{expected_rows:>8,} rows | "
        f"CSV: {csv_path.stat().st_size / 1024:>9,.2f} KB | "
        f"Parquet: {parquet_path.stat().st_size / 1024:>8,.2f} KB | "
        "PASSED"
    )

    return metadata

engine = get_engine()
datasets = []

print("NEXUSDW DATA EXPORT PIPELINE")
print("=" * 100)

try:

    with engine.connect() as connection:

        connection.execute(
            text(
                "SET TRANSACTION ISOLATION LEVEL "
                "REPEATABLE READ READ ONLY"
            )
        )

        for table, keys in tables.items():

            source = f"marts.{table}"
            order_by = ", ".join(keys)

            expected_rows = connection.execute(
                text(f"SELECT COUNT(*) FROM {source}")
            ).scalar_one()

            frame = pd.read_sql_query(
                text(
                    f"SELECT * FROM {source} "
                    f"ORDER BY {order_by}"
                ),
                connection,
                coerce_float=False
            )

            datasets.append(
                export_dataset(
                    table,
                    frame,
                    source,
                    expected_rows
                )
            )

        # Export the advanced SQL analytical reports.

        for path in sorted(
            (ROOT / "analytics/sql").glob("*.sql")
        ):

            sql = path.read_text(encoding="utf-8")

            frame = pd.read_sql_query(
                text(sql),
                connection,
                coerce_float=False
            )

            origin = (
                "real"
                if int(path.name.split("_")[0]) <= 6
                else "synthetic"
            )

            if "data_origin" not in frame.columns:
                frame["data_origin"] = origin

            datasets.append(
                export_dataset(
                    f"analytics_{path.stem}",
                    frame,
                    path.relative_to(ROOT).as_posix(),
                    len(frame)
                )
            )

    totals = {
        format_name: sum(
            dataset["files"][format_name]["size_bytes"]
            for dataset in datasets
        )
        for format_name in ["csv", "parquet", "json"]
    }

    manifest = {
        "manifest_version": 1,
        "project": "NexusDW",
        "generated_at_utc": datetime.now(
            timezone.utc
        ).isoformat(),
        "historical_data_start": "2009-12-01",
        "historical_data_end": "2011-12-09",
        "currency": "GBP",
        "data_notice": (
            "Historical retail transactions and simulated "
            "operational datasets. Not live retailer data."
        ),
        "json_decimal_encoding": "string",
        "dataset_count": len(datasets),
        "total_exported_rows": sum(
            dataset["records"] for dataset in datasets
        ),
        "total_size_bytes_by_format": totals,
        "datasets": datasets
    }

    manifest_path = EXPORT / "export_manifest.json"

    manifest_path.write_text(
        json.dumps(manifest, indent=2),
        encoding="utf-8"
    )

    print("=" * 100)
    print(f"Datasets exported: {len(datasets)}")
    print(f"CSV files: {len(datasets)}")
    print(f"Parquet files: {len(datasets)}")
    print(f"JSON files: {len(datasets)}")
    print(f"Exported data files: {len(datasets) * 3}")
    print(f"Total analytical rows: {manifest['total_exported_rows']:,}")

    for format_name, size in totals.items():
        print(
            f"{format_name.upper()} storage: "
            f"{size / 1024 / 1024:,.3f} MB"
        )

    print(
        "Parquet size reduction vs CSV: "
        f"{100 * (1 - totals['parquet'] / totals['csv']):.2f}%"
    )

    print("Export manifest: data/exports/export_manifest.json")
    print("Export validation: ALL PASSED")
    print("Data export pipeline completed successfully.")

finally:
    engine.dispose()
