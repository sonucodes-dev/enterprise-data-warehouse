import pandas as pd

from src.utils.synthetic_config import load_synthetic_config
from src.utils.shipment_rules import load_shipment_rules
from src.utils.synthetic_helpers import get_date_range

config = load_synthetic_config()
rules = load_shipment_rules()

df = pd.read_csv(
    config["datasets"]["shipments"]["output"],
    dtype={"invoice_no": str}
)

df["event_timestamp"] = pd.to_datetime(
    df["event_timestamp"],
    errors="coerce"
)

df = df.sort_values(["shipment_id", "event_sequence"])

groups = df.groupby("shipment_id")
start, end = get_date_range()

expected_sequence = tuple(rules["event_sequence"])
expected_numbers = tuple(range(1, rules["events_per_shipment"] + 1))

checks = {
    "Invalid event counts": (
        groups.size() != rules["events_per_shipment"]
    ).sum(),

    "Invalid lifecycle sequences": (
        groups["event_type"].agg(tuple).map(
            lambda x: x != expected_sequence
        )
    ).sum(),

    "Invalid sequence numbers": (
        groups["event_sequence"].agg(tuple).map(
            lambda x: x != expected_numbers
        )
    ).sum(),

    "Invalid chronological events": (
        groups["event_timestamp"].diff().dt.total_seconds() <= 0
    ).sum(),

    "Invalid event timestamps": df["event_timestamp"].isna().sum(),

    "Events outside simulation period": (
        ~df["event_timestamp"].dt.normalize().between(
            pd.Timestamp(start),
            pd.Timestamp(end)
        )
    ).sum(),

    "Inconsistent invoice references": (
        groups["invoice_no"].nunique() != 1
    ).sum()
}

print("SHIPMENT LIFECYCLE VALIDATION")
print("-" * 55)
print(f"Total shipments: {df['shipment_id'].nunique():,}")

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Shipment lifecycle validation failed.")

print("\nAll shipment lifecycle checks passed.")
