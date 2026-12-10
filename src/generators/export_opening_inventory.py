import csv
from pathlib import Path

from src.generators.opening_inventory import generate_opening_inventory
from src.utils.synthetic_helpers import get_date_range

ROOT = Path(__file__).resolve().parents[2]


def export_opening_inventory():
    records = generate_opening_inventory()
    start, _ = get_date_range()

    output = ROOT / "data/raw/synthetic/opening_inventory.csv"
    output.parent.mkdir(parents=True, exist_ok=True)

    fields = [
        "warehouse_id",
        "stock_code",
        "opening_quantity",
        "snapshot_date",
        "data_origin"
    ]

    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for record in records:
            writer.writerow({
                **record,
                "snapshot_date": start.isoformat()
            })

    print("Opening inventory exported successfully.")
    print(f"Records exported: {len(records):,}")
    print(f"Total opening units: {sum(r['opening_quantity'] for r in records):,}")
    print(f"File: {output}")


if __name__ == "__main__":
    export_opening_inventory()
