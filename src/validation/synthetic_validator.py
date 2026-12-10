from datetime import date
from src.utils.synthetic_config import load_synthetic_config


def validate_synthetic_config():
    config = load_synthetic_config()
    simulation = config["simulation"]

    assert isinstance(simulation["seed"], int), "Invalid seed"
    assert simulation["data_origin"] == "synthetic", "Invalid data origin"
    assert simulation["currency"] == "GBP", "Invalid currency"

    start = date.fromisoformat(simulation["date_start"])
    end = date.fromisoformat(simulation["date_end"])

    assert start <= end, "Invalid date range"

    for name, settings in config["datasets"].items():
        assert isinstance(settings["records"], int), f"Invalid count: {name}"
        assert settings["records"] > 0, f"Invalid record count: {name}"
        assert settings["output"].startswith("data/raw/synthetic/"), f"Invalid output: {name}"

        print(f"{name.capitalize()} configuration: PASSED")

    print("All synthetic configuration checks passed.")


if __name__ == "__main__":
    validate_synthetic_config()
