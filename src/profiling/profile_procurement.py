from decimal import Decimal

import pandas as pd

from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()

df = pd.read_csv(
    config["datasets"]["procurement"]["output"],
    dtype={
        "stock_code": "string",
        "is_on_time": "boolean",
        "ordered_value": "string",
        "received_value": "string",
        "accepted_value": "string",
        "rejected_value": "string",
        "outstanding_value": "string"
    }
)

money_columns = [
    "ordered_value",
    "received_value",
    "accepted_value",
    "rejected_value",
    "outstanding_value"
]

for column in money_columns:
    df[column] = df[column].map(Decimal)

delivered = df[df["order_status"].isin([
    "RECEIVED",
    "PARTIALLY_RECEIVED"
])]

active = df[df["order_status"] != "CANCELLED"]

print("PROCUREMENT PERFORMANCE SUMMARY")
print("-" * 65)

print(f"Total purchase orders: {len(df):,}")
print(f"Unique suppliers: {df['supplier_id'].nunique():,}")
print(f"Unique products: {df['stock_code'].nunique():,}")

print("\nQUANTITY PERFORMANCE")
print("-" * 65)

for column in [
    "ordered_quantity",
    "received_quantity",
    "accepted_quantity",
    "rejected_quantity",
    "outstanding_quantity"
]:
    print(f"{column}: {df[column].sum():,}")

fulfillment = (
    active["received_quantity"].sum()
    / active["ordered_quantity"].sum() * 100
)

rejection = (
    df["rejected_quantity"].sum()
    / df["received_quantity"].sum() * 100
)

print(f"Active order fulfillment rate: {fulfillment:.2f}%")
print(f"Unit rejection rate: {rejection:.2f}%")

print("\nFINANCIAL PERFORMANCE")
print("-" * 65)

for column in money_columns:
    print(f"{column}: GBP {df[column].sum():,.2f}")

print("\nSUPPLIER DELIVERY PERFORMANCE")
print("-" * 65)

print(f"Orders with receipts: {len(delivered):,}")
print(f"On-time delivery rate: {delivered['is_on_time'].mean() * 100:.2f}%")
print(f"Average lead time: {delivered['actual_lead_time_days'].mean():.2f} days")
print(f"Average delivery delay: {delivered['delay_days'].mean():.2f} days")

print("\nTOP 10 SUPPLIERS BY ACCEPTED GOODS VALUE")
print("-" * 65)

summary = df.groupby("supplier_id").agg(
    purchase_orders=("purchase_order_id", "count"),
    accepted_value=("accepted_value", "sum"),
    rejected_units=("rejected_quantity", "sum")
)

summary = summary.sort_values(
    "accepted_value",
    ascending=False
).head(10)

print(summary.to_string())

print("\nProcurement performance profiling completed.")
