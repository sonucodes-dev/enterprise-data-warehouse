from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_source_config():
    config_path = ROOT / "config" / "sources.yml"

    with config_path.open("r", encoding="utf-8") as file:
        return yaml.safe_load(file)


if __name__ == "__main__":
    config = load_source_config()

    print("Source:", config["source_name"])
    print("Expected records:", config["expected_records"])
    print("Target table:", config["target_table"])
