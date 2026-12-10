import csv
from pathlib import Path

from src.generators.warehouse_master import get_warehouses
from src.generators.supplier_master import get_suppliers
from src.generators.carrier_master import get_carriers
from src.generators.finance_master import get_finance_accounts
from src.generators.product_supplier_mapping import (
    generate_product_supplier_mapping
)

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "data" / "raw" / "synthetic"


def export_master(filename, records):
    records = list(records)

    if not records:
        raise ValueError(f"No records found for {filename}")

    path = OUTPUT / filename

    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(records[0].keys())
        )

        writer.writeheader()
        writer.writerows(records)

    print(f"{filename:<35} {len(records):>10,} records")

    return len(records)


def export_master_data():
    OUTPUT.mkdir(parents=True, exist_ok=True)

    accounts = [
        {"transaction_type": name, **details}
        for name, details in get_finance_accounts().items()
    ]

    datasets = {
        "warehouses.csv": get_warehouses(),
        "suppliers.csv": get_suppliers(),
        "carriers.csv": get_carriers(),
        "finance_accounts.csv": accounts,
        "product_suppliers.csv": generate_product_supplier_mapping()
    }

    print("SYNTHETIC MASTER DATA EXPORT")
    print("-" * 60)

    total = 0

    for filename, records in datasets.items():
        total += export_master(filename, records)

    print("-" * 60)
    print(f"Total master records exported: {total:,}")
    print("Master data export completed successfully.")


if __name__ == "__main__":
    export_master_data()
