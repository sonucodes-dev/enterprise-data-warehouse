from pathlib import Path

import yaml

from src.utils.synthetic_config import load_synthetic_config

ROOT = Path(__file__).resolve().parents[2]


def load_procurement_rules():
    path = ROOT / "config" / "procurement_rules.yml"

    with path.open("r", encoding="utf-8-sig") as file:
        rules = yaml.safe_load(file)["procurement_rules"]

    for section in ["quantity", "unit_cost"]:
        minimum = rules[section]["minimum"]
        maximum = rules[section]["maximum"]

        if not 0 < minimum <= maximum:
            raise ValueError(f"Invalid range: {section}")

    weights = rules["purchase_order_status"]

    if sum(weights.values()) != 100:
        raise ValueError("Status weights must total 100.")

    if any(weight <= 0 for weight in weights.values()):
        raise ValueError("Status weights must be positive.")

    for name, value in rules["quality"].items():
        if not 0 <= value <= 1:
            raise ValueError(f"Invalid quality setting: {name}")

    if any(value < 0 for value in rules["delivery"].values()):
        raise ValueError("Invalid delivery settings.")

    if not rules["payment_terms"] or any(
        days <= 0 for days in rules["payment_terms"]
    ):
        raise ValueError("Invalid payment terms.")

    if rules["currency"] != "GBP":
        raise ValueError("Invalid currency.")

    if rules["decimal_places"] != 2:
        raise ValueError("Invalid monetary precision.")

    return rules


if __name__ == "__main__":
    rules = load_procurement_rules()
    config = load_synthetic_config()

    print("Procurement configuration loaded successfully.")
    print(f"Order statuses: {len(rules['purchase_order_status'])}")
    print(f"Payment terms: {rules['payment_terms']}")
    print(f"Currency: {rules['currency']}")
    print(f"Target records: {config['datasets']['procurement']['records']:,}")
    print("Configuration validation: PASSED")
