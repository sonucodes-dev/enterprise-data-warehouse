from pathlib import Path
import hashlib
import json
import re
import pyarrow.parquet as pq

ROOT = Path(__file__).resolve().parents[2]

PUBLIC = ROOT / "apps/web/public/data"
CATALOG = PUBLIC / "catalog.json"

APPROVED = {
    "mart_sales_daily",
    "mart_sales_monthly",
    "mart_sales_product",
    "mart_sales_country",
    "mart_inventory_stock",
    "mart_inventory_warehouse",
    "mart_inventory_monthly",
    "mart_logistics_monthly",
    "mart_logistics_carrier",
    "mart_logistics_country",
    "mart_finance_monthly",
    "mart_finance_department",
    "mart_procurement_monthly",
    "mart_procurement_supplier",
    "mart_procurement_status",
    "mart_executive_kpis",
    "analytics_01_monthly_sales_growth",
    "analytics_02_running_sales_total",
    "analytics_03_product_pareto_analysis",
    "analytics_05_customer_cohort_retention",
    "analytics_06_country_sales_contribution",
    "analytics_07_inventory_abc_analysis",
    "analytics_08_inventory_stock_alerts",
    "analytics_09_carrier_performance_ranking",
    "analytics_10_supplier_performance_ranking",
    "analytics_11_finance_expense_contribution",
    "analytics_12_shipment_delivery_percentiles",
}

BLOCKED_FIELDS = {
    "customer_id",
    "customer_key",
    "customerid",
    "invoice_id",
    "invoice_no",
    "invoice_number",
    "invoice",
    "email",
    "phone",
    "password",
    "db_password",
    "access_token",
    "secret",
    "connection_string",
}

def normalize_field(name):
    return re.sub(
        r"[^a-z0-9]",
        "",
        str(name).lower(),
    )

BLOCKED_NORMALIZED = {
    normalize_field(field)
    for field in BLOCKED_FIELDS
}

def main():
    catalog = json.loads(
        CATALOG.read_text(encoding="utf-8-sig")
    )

    accepted = [
        dataset
        for dataset in catalog["datasets"]
        if dataset["name"] in APPROVED
    ]

    names = {
        dataset["name"]
        for dataset in accepted
    }

    if names != APPROVED:
        raise RuntimeError(
            "Public dataset inventory mismatch: "
            + str(sorted(APPROVED - names))
        )

    if len(accepted) != len(APPROVED):
        raise RuntimeError(
            "Duplicate public dataset names"
        )

    validated_files = set()

    for dataset in accepted:
        name = dataset["name"]

        expected_columns = list(dataset["columns"])

        for field in expected_columns:
            if normalize_field(field) in BLOCKED_NORMALIZED:
                raise RuntimeError(
                    f"Restricted field: {name}.{field}"
                )

        for extension in ["json", "parquet"]:
            metadata = dataset[extension]

            expected_url = (
                f"data/{extension}/{name}.{extension}"
            )

            if metadata["url"].lstrip("/") != expected_url:
                raise RuntimeError(
                    f"Unexpected dataset path: {name}"
                )

            path = (
                PUBLIC / extension /
                f"{name}.{extension}"
            )

            if not path.is_file():
                raise FileNotFoundError(path)

            if path.stat().st_size != metadata["size_bytes"]:
                raise RuntimeError(
                    f"File size mismatch: {name}"
                )

            digest = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

            if digest != metadata["sha256"]:
                raise RuntimeError(
                    f"Checksum mismatch: {name}"
                )

            if extension == "json":
                rows = json.loads(
                    path.read_text(encoding="utf-8-sig")
                )

                if not isinstance(rows, list):
                    raise RuntimeError(
                        f"Invalid JSON records: {name}"
                    )

                if len(rows) != dataset["records"]:
                    raise RuntimeError(
                        f"JSON row count mismatch: {name}"
                    )

                for row in rows:
                    if set(row) != set(expected_columns):
                        raise RuntimeError(
                            f"JSON schema mismatch: {name}"
                        )

            else:
                parquet = pq.ParquetFile(path)

                if parquet.metadata.num_rows != dataset["records"]:
                    raise RuntimeError(
                        f"Parquet row count mismatch: {name}"
                    )

                if set(parquet.schema_arrow.names) != set(expected_columns):
                    raise RuntimeError(
                        f"Parquet schema mismatch: {name}"
                    )

            validated_files.add(path.resolve())

        print(f"PASS: {name}")

    # Remove unapproved generated files from the public
    # directories only. Private analytical exports remain.

    removed = 0

    for extension in ["json", "parquet"]:
        directory = PUBLIC / extension

        for path in directory.iterdir():
            if (
                path.is_file()
                and path.resolve() not in validated_files
            ):
                path.unlink()
                removed += 1
                print(f"EXCLUDED: {path.name}")

    catalog["datasets"] = accepted
    catalog["dataset_count"] = len(accepted)

    CATALOG.write_text(
        json.dumps(catalog, indent=2),
        encoding="utf-8"
    )

    print("=" * 70)
    print(f"Approved public datasets: {len(accepted)}")
    print(f"Validated public files: {len(validated_files)}")
    print(f"Unapproved files removed: {removed}")
    print("Customer-level RFM export: EXCLUDED")
    print("Public export safety gate: PASSED")
    print("=" * 70)

if __name__ == "__main__":
    main()
