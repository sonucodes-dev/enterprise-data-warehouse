import csv
from itertools import chain
from pathlib import Path

from src.generators.linked_finance import generate_linked_expenses
from src.generators.additional_finance import generate_additional_finance
from src.utils.synthetic_config import load_synthetic_config

ROOT = Path(__file__).resolve().parents[2]


def export_finance():
    config = load_synthetic_config()["datasets"]["finance"]
    output = ROOT / config["output"]
    output.parent.mkdir(parents=True, exist_ok=True)

    records = chain(
        generate_linked_expenses(),
        generate_additional_finance()
    )

    fields = [
        "transaction_id",
        "transaction_date",
        "transaction_type",
        "account_code",
        "department",
        "account_type",
        "warehouse_id",
        "reference_type",
        "reference_id",
        "amount",
        "signed_amount",
        "currency",
        "data_origin"
    ]

    count = 0

    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()

        for count, record in enumerate(records, start=1):
            writer.writerow({
                "transaction_id": f"FIN{count:09d}",
                **record
            })

    if count != config["records"]:
        raise ValueError("Financial record count mismatch.")

    print("Financial data generation completed successfully.")
    print(f"Records generated: {count:,}")
    print(f"File: {output}")
    print(f"File size: {output.stat().st_size / 1024**2:.2f} MiB")


if __name__ == "__main__":
    export_finance()
