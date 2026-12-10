import pandas as pd

from src.utils.synthetic_config import load_synthetic_config
from src.utils.procurement_rules import load_procurement_rules

config = load_synthetic_config()
rules = load_procurement_rules()

df = pd.read_csv(
    config["datasets"]["procurement"]["output"],
    dtype={
        "stock_code": "string",
        "supplier_id": "string",
        "warehouse_id": "string",
        "is_on_time": "boolean"
    }
)

nullable_columns = [
    "actual_delivery_date",
    "actual_lead_time_days",
    "delay_days",
    "is_on_time",
    "rejection_rate"
]

mandatory = df.drop(columns=nullable_columns)

checks = {
    "Record count mismatch": abs(
        len(df) - config["datasets"]["procurement"]["records"]
    ),
    "Duplicate purchase order IDs": (
        df["purchase_order_id"].duplicated().sum()
    ),
    "Missing mandatory values": mandatory.isna().sum().sum(),
    "Invalid order statuses": (
        ~df["order_status"].isin(rules["purchase_order_status"])
    ).sum(),
    "Invalid ordered quantities": (
        ~df["ordered_quantity"].between(
            rules["quantity"]["minimum"],
            rules["quantity"]["maximum"]
        )
    ).sum(),
    "Invalid unit costs": (
        ~df["unit_cost"].between(
            rules["unit_cost"]["minimum"],
            rules["unit_cost"]["maximum"]
        )
    ).sum(),
    "Invalid payment terms": (
        ~df["payment_terms_days"].isin(rules["payment_terms"])
    ).sum(),
    "Invalid currencies": (df["currency"] != "GBP").sum(),
    "Invalid data origins": (df["data_origin"] != "synthetic").sum()
}

print("PROCUREMENT DATA QUALITY REPORT")
print("-" * 60)

print(f"Total records: {len(df):,}")

for name, errors in checks.items():
    print(f"{name}: {errors}")

print("\nPurchase order status distribution:")
print(df["order_status"].value_counts().to_string())

if any(checks.values()):
    raise ValueError("Procurement data quality validation failed.")

print("\nAll procurement data quality checks passed.")
