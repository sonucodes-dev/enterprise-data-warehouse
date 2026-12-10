import pandas as pd
from src.utils.synthetic_config import load_synthetic_config
from src.generators.warehouse_master import get_warehouses

config = load_synthetic_config()

df = pd.read_csv(
    config["datasets"]["inventory"]["output"],
    dtype={"stock_code": str}
)

df = df.sort_values(["movement_date", "movement_id"])

keys = ["warehouse_id", "stock_code"]

df["running_balance"] = df.groupby(keys)["quantity_change"].cumsum()

opening = (
    df.groupby(keys)["running_balance"]
    .min()
    .clip(upper=0)
    .abs()
    .groupby("warehouse_id")
    .sum()
)

print("OPENING STOCK REQUIREMENTS")
print("-" * 65)

for warehouse in get_warehouses():
    wid = warehouse["warehouse_id"]
    required = int(opening.get(wid, 0))
    capacity = warehouse["capacity"]

    print(
        f"{wid} | Required: {required:,} | "
        f"Capacity: {capacity:,} | "
        f"Feasible: {required <= capacity}"
    )

print(f"\nTotal minimum opening stock: {opening.sum():,}")
