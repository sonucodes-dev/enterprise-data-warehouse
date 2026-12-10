import pandas as pd
import numpy as np

from src.utils.synthetic_config import load_synthetic_config
from src.utils.shipment_rules import load_shipment_rules

config = load_synthetic_config()
rules = load_shipment_rules()

df = pd.read_csv(config["datasets"]["shipments"]["output"])

created = df[df["event_type"] == "CREATED"].set_index("shipment_id")
delivered = df[df["event_type"] == "DELIVERED"].set_index("shipment_id")

created_at = pd.to_datetime(created["event_timestamp"])
delivered_at = pd.to_datetime(delivered["event_timestamp"])
promised_at = pd.to_datetime(delivered["promised_delivery_at"])

duration = (delivered_at - created_at).dt.total_seconds() / 3600
delay = ((delivered_at - promised_at).dt.total_seconds() / 3600).clip(lower=0)

expected_on_time = delivered_at <= promised_at
expected_status = np.where(expected_on_time, "ON_TIME", "LATE")

shipping = rules["shipping_cost"]

expected_cost = (
    delivered["package_count"] * shipping["base_cost_gbp"]
    + delivered["total_weight_kg"] * shipping["cost_per_kg_gbp"]
)

expected_cost *= np.where(
    delivered["destination_country"] == "United Kingdom",
    1,
    shipping["international_multiplier"]
)

checks = {
    "Delivery duration mismatches": (
        ~np.isclose(delivered["delivery_duration_hours"], duration)
    ).sum(),

    "Delivery delay mismatches": (
        ~np.isclose(delivered["delay_hours"], delay)
    ).sum(),

    "On-time flag mismatches": (
        delivered["is_on_time"] != expected_on_time
    ).sum(),

    "SLA status mismatches": (
        delivered["sla_status"] != expected_status
    ).sum(),

    "Shipping cost mismatches": (
        ~np.isclose(
            delivered["shipping_cost_gbp"],
            expected_cost,
            atol=0.005001,
            rtol=0
        )
    ).sum(),

    "Package weight mismatches": (
        ~np.isclose(
            delivered["total_weight_kg"],
            delivered["package_count"] * delivered["weight_per_package_kg"]
        )
    ).sum()
}

print("SHIPMENT SLA AND COST VALIDATION")
print("-" * 55)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Shipment SLA and cost validation failed.")

print("\nAll shipment SLA and cost checks passed.")
