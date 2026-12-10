import pandas as pd
from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()
settings = config["datasets"]["inventory"]

df = pd.read_csv(settings["output"], dtype={"stock_code": str})

print("INVENTORY DATA QUALITY REPORT")
print("-" * 45)

print(f"Total records: {len(df):,}")
print(f"Duplicate movement IDs: {df['movement_id'].duplicated().sum()}")
print(f"Missing values: {df.isna().sum().sum()}")
print(f"Zero quantity movements: {(df['quantity_change'] == 0).sum()}")
print(f"Invalid unit costs: {(df['unit_cost'] <= 0).sum()}")
print(f"Invalid data origins: {(df['data_origin'] != 'synthetic').sum()}")

print("\nMovement type distribution:")
print(df["movement_type"].value_counts().to_string())

print("\nWarehouse distribution:")
print(df["warehouse_id"].value_counts().to_string())
