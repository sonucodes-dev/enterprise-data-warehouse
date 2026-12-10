import csv
from pathlib import Path

from src.generators.procurement_generator import generate_procurement_records
from src.utils.synthetic_config import load_synthetic_config

ROOT = Path(__file__).resolve().parents[2]


def export_procurement():
    config = load_synthetic_config()["datasets"]["procurement"]
    output = ROOT / config["output"]
    output.parent.mkdir(parents=True, exist_ok=True)

    records = generate_procurement_records()
    first_record = next(records)

    count = 1

    with output.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(
            file,
            fieldnames=list(first_record.keys())
        )

        writer.writeheader()
        writer.writerow(first_record)

        for record in records:
            writer.writerow(record)
            count += 1

    if count != config["records"]:
        raise ValueError("Procurement record count mismatch.")

    print("Procurement generation completed successfully.")
    print(f"Records generated: {count:,}")
    print(f"File: {output}")
    print(f"File size: {output.stat().st_size / 1024**2:.2f} MiB")


if __name__ == "__main__":
    export_procurement()
