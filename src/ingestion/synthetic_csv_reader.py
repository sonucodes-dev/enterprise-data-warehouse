import csv
from pathlib import Path

from src.validation.synthetic_manifest_validator import (
    load_synthetic_manifest
)

ROOT = Path(__file__).resolve().parents[2]


def read_synthetic_records(dataset):
    path = ROOT / dataset["file_path"]

    with path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != dataset["columns"]:
            raise ValueError(f"Unexpected CSV columns: {path}")

        for row_number, row in enumerate(reader, start=2):
            if None in row or any(
                value is None for value in row.values()
            ):
                raise ValueError(
                    f"Invalid CSV structure at record {row_number}"
                )

            record = {
                column: value if value != "" else None
                for column, value in row.items()
            }

            record["source_row_number"] = row_number

            yield record


if __name__ == "__main__":
    manifest = load_synthetic_manifest()

    print("SYNTHETIC CSV READER TEST")
    print("-" * 65)

    total = 0

    for name, dataset in manifest["datasets"].items():
        count = sum(
            1 for _ in read_synthetic_records(dataset)
        )

        if count != dataset["expected_records"]:
            raise ValueError(f"Record count mismatch: {name}")

        total += count

        print(f"{name:<25} {count:>10,} records | PASSED")

    print("-" * 65)
    print(f"Datasets read: {len(manifest['datasets'])}")
    print(f"Total records read: {total:,}")
    print("Synthetic CSV reader test completed successfully.")
