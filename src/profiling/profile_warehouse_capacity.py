import pandas as pd

from src.generators.warehouse_master import get_warehouses
from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()

df = pd.read_csv(config["datasets"]["inventory"]["output"])
opening = pd.read_csv("data/raw/synthetic/opening_inventory.csv")

df = df.sort_values(["movement_date", "movement_id"])

opening_totals = opening.groupby("warehouse_id")["opening_quantity"].sum()

df["warehouse_balance"] = (
    df["warehouse_id"].map(opening_totals) +
    df.groupby("warehouse_id")["quantity_change"].cumsum()
)

print("WAREHOUSE CAPACITY AND STOCK SUMMARY")
print("-" * 90)

total_closing = 0

for warehouse in get_warehouses():
    wid = warehouse["warehouse_id"]
    capacity = warehouse["capacity"]
    movements = df[df["warehouse_id"] == wid]

    initial = int(opening_totals.get(wid, 0))
    closing = initial + int(movements["quantity_change"].sum())
    peak = max(initial, int(movements["warehouse_balance"].max()))

    total_closing += closing

    print(
        f"{wid} | Opening: {initial:,} | "
        f"Closing: {closing:,} | "
        f"Peak: {peak:,} | "
        f"Peak utilization: {peak / capacity:.2%}"
    )

print(f"\nTotal opening stock: {opening_totals.sum():,}")
print(f"Total closing stock: {total_closing:,}")
print(f"Net stock movement: {df['quantity_change'].sum():,}")
