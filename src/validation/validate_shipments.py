import pandas as pd

from src.utils.synthetic_config import load_synthetic_config
from src.utils.shipment_rules import load_shipment_rules

config = load_synthetic_config()
rules = load_shipment_rules()

df = pd.read_csv(
    config["datasets"]["shipments"]["output"],
    dtype={"invoice_no": str}
)

package = rules["package"]

checks = {
    "Record count mismatch": abs(
        len(df) - config["datasets"]["shipments"]["records"]
    ),
    "Duplicate event IDs": df["event_id"].duplicated().sum(),
    "Missing values": df.isna().sum().sum(),
    "Invalid package counts": (df["package_count"] <= 0).sum(),
    "Invalid package weights": (
        ~df["weight_per_package_kg"].between(
            package["weight_kg_min"],
            package["weight_kg_max"]
        )
    ).sum(),
    "Invalid shipping costs": (df["shipping_cost_gbp"] <= 0).sum(),
    "Invalid data origins": (df["data_origin"] != "synthetic").sum(),
    "Invalid event types": (
        ~df["event_type"].isin(rules["event_sequence"])
    ).sum(),
    "Invalid currencies": (df["currency"] != "GBP").sum()
}

print("SHIPMENT DATA QUALITY REPORT")
print("-" * 55)
print(f"Total events: {len(df):,}")
print(f"Unique shipments: {df['shipment_id'].nunique():,}")
print(f"Unique invoices: {df['invoice_no'].nunique():,}")

for name, errors in checks.items():
    print(f"{name}: {errors}")

print("\nEvent distribution:")
print(df["event_type"].value_counts().to_string())

if any(checks.values()):
    raise ValueError("Shipment data quality validation failed.")

print("\nAll shipment data quality checks passed.")
