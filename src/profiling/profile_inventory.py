import pandas as pd

from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()
df = pd.read_csv(config["datasets"]["inventory"]["output"])

summary = df.groupby("warehouse_id").agg(
    total_movements=("movement_id", "count"),
    inbound_units=("quantity_change", lambda x: x[x > 0].sum()),
    outbound_units=("quantity_change", lambda x: -x[x < 0].sum()),
    net_movement=("quantity_change", "sum")
)

print("WAREHOUSE INVENTORY MOVEMENT SUMMARY")
print("-" * 75)
print(summary.to_string())

print(f"\nTotal inbound units: {summary['inbound_units'].sum():,}")
print(f"Total outbound units: {summary['outbound_units'].sum():,}")
print(f"Net inventory movement: {summary['net_movement'].sum():,}")
