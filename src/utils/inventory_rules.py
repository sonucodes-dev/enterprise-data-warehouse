from pathlib import Path
import yaml

ROOT = Path(__file__).resolve().parents[2]


def load_inventory_rules():
    path = ROOT / "config" / "inventory_rules.yml"

    with path.open("r", encoding="utf-8-sig") as file:
        rules = yaml.safe_load(file)["inventory_rules"]

    if sum(rules["movement_weights"].values()) != 100:
        raise ValueError("Movement weights must total 100.")

    if rules["opening_stock_per_product"] < 0:
        raise ValueError("Opening stock cannot be negative.")

    if rules["max_movement_quantity"] <= 0:
        raise ValueError("Maximum movement quantity must be positive.")

    if not 0 < rules["unit_cost"]["minimum"] <= rules["unit_cost"]["maximum"]:
        raise ValueError("Invalid unit cost range.")

    return rules


if __name__ == "__main__":
    rules = load_inventory_rules()

    print("Inventory rules loaded successfully.")
    print(f"Opening stock per product: {rules['opening_stock_per_product']}")
    print(f"Maximum movement quantity: {rules['max_movement_quantity']}")
    print(f"Allow negative stock: {rules['allow_negative_stock']}")
    print(f"Enforce warehouse capacity: {rules['enforce_warehouse_capacity']}")
    print(f"Total movement weights: {sum(rules['movement_weights'].values())}")
    print("Configuration validation: PASSED")
