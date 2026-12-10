import pandas as pd

from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()
df = pd.read_csv(config["datasets"]["shipments"]["output"])

shipments = df[df["event_type"] == "DELIVERED"].copy()

shipments["shipment_type"] = shipments["destination_country"].apply(
    lambda country: "Domestic" if country == "United Kingdom"
    else "International"
)

print("SHIPMENT PERFORMANCE SUMMARY")
print("-" * 60)

print(f"Total shipments: {len(shipments):,}")
print(f"Total units shipped: {shipments['total_units'].sum():,}")
print(f"Total packages: {shipments['package_count'].sum():,}")
print(f"Total shipping cost: GBP {shipments['shipping_cost_gbp'].sum():,.2f}")
print(f"Average shipping cost: GBP {shipments['shipping_cost_gbp'].mean():,.2f}")
print(f"Average delivery hours: {shipments['delivery_duration_hours'].mean():.2f}")
print(f"On-time delivery rate: {shipments['is_on_time'].mean():.2%}")
print(f"Late shipments: {(shipments['sla_status'] == 'LATE').sum():,}")

print("\nSHIPMENT TYPE PERFORMANCE")
print("-" * 60)

summary = shipments.groupby("shipment_type").agg(
    shipments=("shipment_id", "count"),
    avg_delivery_hours=("delivery_duration_hours", "mean"),
    on_time_rate=("is_on_time", "mean"),
    total_shipping_cost=("shipping_cost_gbp", "sum")
)

summary["on_time_rate"] *= 100

print(summary.round(2).to_string())
