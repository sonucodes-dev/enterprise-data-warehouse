import csv
import hashlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]

DATASETS = {
    "inventory": 200000,
    "shipments": 150000,
    "finance": 100000,
    "procurement": 50000,
    "opening_inventory": 18500,
    "warehouses": 5,
    "suppliers": 100,
    "carriers": 10,
    "finance_accounts": 7,
    "product_suppliers": 10551
}


def generate_manifest():
    manifest = {
        "manifest_version": 1,
        "data_origin": "synthetic",
        "datasets": {}
    }

    print("SYNTHETIC DATASET MANIFEST")
    print("-" * 70)

    total = 0

    for name, expected_count in DATASETS.items():
        relative_path = f"data/raw/synthetic/{name}.csv"
        path = ROOT / relative_path

        if not path.is_file():
            raise FileNotFoundError(path)

        with path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.reader(file)
            columns = next(reader)
            record_count = sum(1 for _ in reader)

        if record_count != expected_count:
            raise ValueError(f"Record count mismatch: {name}")

        with path.open("rb") as file:
            checksum = hashlib.file_digest(file, "sha256").hexdigest()

        manifest["datasets"][name] = {
            "file_path": relative_path,
            "target_table": f"bronze.raw_{name}",
            "expected_records": expected_count,
            "file_size_bytes": path.stat().st_size,
            "sha256": checksum,
            "columns": columns,
            "data_origin": "synthetic"
        }

        total += record_count

        print(
            f"{name:<25} "
            f"{record_count:>10,} records | "
            f"{path.stat().st_size / 1024**2:>7.2f} MiB"
        )

    output = ROOT / "config" / "synthetic_manifest.yml"

    with output.open("w", encoding="utf-8") as file:
        yaml.safe_dump(manifest, file, sort_keys=False)

    print("-" * 70)
    print(f"Total datasets: {len(DATASETS)}")
    print(f"Total records: {total:,}")
    print(f"Manifest: {output}")
    print("Synthetic manifest generated successfully.")


if __name__ == "__main__":
    generate_manifest()
