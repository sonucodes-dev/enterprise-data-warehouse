from pathlib import Path
import yaml

from src.utils.synthetic_config import load_synthetic_config

ROOT = Path(__file__).resolve().parents[2]


def load_finance_rules():
    path = ROOT / "config" / "finance_rules.yml"

    with path.open("r", encoding="utf-8-sig") as file:
        rules = yaml.safe_load(file)["finance_rules"]

    weights = rules["transaction_types"]
    ranges = rules["amount_ranges"]

    if sum(weights.values()) != 100:
        raise ValueError("Transaction weights must total 100.")

    if any(weight <= 0 for weight in weights.values()):
        raise ValueError("Transaction weights must be positive.")

    if set(weights) != set(ranges):
        raise ValueError("Transaction categories and ranges do not match.")

    for name, limits in ranges.items():
        if len(limits) != 2 or not 0 < limits[0] <= limits[1]:
            raise ValueError(f"Invalid amount range: {name}")

    if not rules["departments"]:
        raise ValueError("Departments cannot be empty.")

    if not rules["payment_methods"]:
        raise ValueError("Payment methods cannot be empty.")

    if rules["currency"] != "GBP":
        raise ValueError("Invalid currency.")

    if rules["decimal_places"] != 2:
        raise ValueError("Financial precision must be two decimal places.")

    return rules


if __name__ == "__main__":
    rules = load_finance_rules()
    config = load_synthetic_config()

    print("Finance configuration loaded successfully.")
    print(f"Transaction categories: {len(rules['transaction_types'])}")
    print(f"Departments: {len(rules['departments'])}")
    print(f"Payment methods: {len(rules['payment_methods'])}")
    print(f"Currency: {rules['currency']}")
    print(f"Target records: {config['datasets']['finance']['records']:,}")
    print("Configuration validation: PASSED")
