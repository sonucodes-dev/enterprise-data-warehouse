import csv
import hashlib
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_synthetic_manifest():
    path = ROOT / "config" / "synthetic_manifest.yml"

    with path.open("r", encoding="utf-8-sig") as file:
        return yaml.safe_load(file)


def validate_synthetic_manifest():
    manifest = load_synthetic_manifest()

    if manifest["manifest_version"] != 1:
        raise ValueError("Unsupported manifest version.")

    if manifest["data_origin"] != "synthetic":
        raise ValueError("Invalid manifest data origin.")

    total = 0

    print("SYNTHETIC SOURCE INTEGRITY VALIDATION")
    print("-" * 65)

    for name, dataset in manifest["datasets"].items():
        path = ROOT / dataset["file_path"]

        if not path.is_file():
            raise FileNotFoundError(path)

        if path.stat().st_size != dataset["file_size_bytes"]:
            raise ValueError(f"File size mismatch: {name}")

        with path.open("rb") as file:
            checksum = hashlib.file_digest(
                file, "sha256"
            ).hexdigest()

        if checksum != dataset["sha256"]:
            raise ValueError(f"Checksum mismatch: {name}")

        with path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.reader(file)
            columns = next(reader)

            if columns != dataset["columns"]:
                raise ValueError(f"Column mismatch: {name}")

            count = 0

            for row in reader:
                if len(row) != len(columns):
                    raise ValueError(
                        f"Invalid row structure: {name}"
                    )

                count += 1

        if count != dataset["expected_records"]:
            raise ValueError(f"Record count mismatch: {name}")

        total += count

        print(f"{name:<25} {count:>10,} records | PASSED")

    print("-" * 65)
    print(f"Datasets validated: {len(manifest['datasets'])}")
    print(f"Records validated: {total:,}")
    print("All synthetic source integrity checks passed.")

    return manifest


if __name__ == "__main__":
    validate_synthetic_manifest()
