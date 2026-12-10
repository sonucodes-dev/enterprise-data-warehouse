import pandas as pd

from src.generators.warehouse_master import get_warehouses
from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()

df = pd.read_csv(
    config["datasets"]["inventory"]["output"],
    dtype={"stock_code": str}
)

opening = pd.read_csv(
    "data/raw/synthetic/opening_inventory.csv",
    dtype={"stock_code": str}
)

keys = ["warehouse_id", "stock_code"]

df = df.sort_values(["movement_date", "movement_id"])

df = df.merge(
    opening[keys + ["opening_quantity"]],
    on=keys,
    how="left",
    validate="many_to_one"
)

if df["opening_quantity"].isna().any():
    raise ValueError("Missing opening inventory references.")

df["stock_balance"] = (
    df["opening_quantity"] +
    df.groupby(keys)["quantity_change"].cumsum()
)

opening_totals = opening.groupby("warehouse_id")["opening_quantity"].sum()

df["warehouse_balance"] = (
    df["warehouse_id"].map(opening_totals) +
    df.groupby("warehouse_id")["quantity_change"].cumsum()
)

capacities = {
    w["warehouse_id"]: w["capacity"]
    for w in get_warehouses()
}

df["capacity"] = df["warehouse_id"].map(capacities)

checks = {
    "Negative product balances": (df["stock_balance"] < 0).sum(),
    "Negative warehouse balances": (df["warehouse_balance"] < 0).sum(),
    "Warehouse capacity violations": (
        df["warehouse_balance"] > df["capacity"]
    ).sum(),
    "Inconsistent product costs": (
        df.groupby("stock_code")["unit_cost"].nunique() > 1
    ).sum()
}

print("INVENTORY CONSTRAINT VALIDATION")
print("-" * 55)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Inventory constraint validation failed.")

print("\nAll inventory constraint checks passed.")
