from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_synthetic_config():
    config_path = ROOT / "config" / "synthetic.yml"

    with config_path.open("r", encoding="utf-8-sig") as file:
        return yaml.safe_load(file)


if __name__ == "__main__":
    config = load_synthetic_config()

    print("Synthetic configuration loaded successfully.")
    print(f"Random seed: {config['simulation']['seed']}")

    total = 0

    for name, settings in config["datasets"].items():
        count = settings["records"]
        total += count
        print(f"{name.capitalize()}: {count:,} records")

    print(f"Total synthetic records: {total:,}")
