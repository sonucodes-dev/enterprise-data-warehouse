import pandas as pd

from src.utils.synthetic_config import load_synthetic_config
from src.utils.synthetic_helpers import get_date_range

config = load_synthetic_config()
start, end = get_date_range()

df = pd.read_csv(
    config["datasets"]["procurement"]["output"],
    dtype={"is_on_time": "boolean"}
)

ordered = pd.to_datetime(df["order_date"], errors="coerce")
expected = pd.to_datetime(df["expected_delivery_date"], errors="coerce")
actual = pd.to_datetime(df["actual_delivery_date"], errors="coerce")

received = df["order_status"].isin([
    "RECEIVED",
    "PARTIALLY_RECEIVED"
])

actual_lead = (actual - ordered).dt.days
expected_lead = (expected - ordered).dt.days
delay = (actual - expected).dt.days.clip(lower=0)

checks = {
    "Invalid order dates": (
        ~ordered.between(pd.Timestamp(start), pd.Timestamp(end))
    ).sum(),

    "Invalid expected delivery dates": (
        expected.isna() | (expected <= ordered)
        | (expected > pd.Timestamp(end))
    ).sum(),

    "Missing actual delivery dates": (
        received & actual.isna()
    ).sum(),

    "Unexpected actual delivery dates": (
        ~received & actual.notna()
    ).sum(),

    "Invalid delivery chronology": (
        received & (actual <= ordered)
    ).sum(),

    "Deliveries outside simulation period": (
        received & ~actual.between(
            pd.Timestamp(start), pd.Timestamp(end)
        )
    ).sum(),

    "Expected lead time mismatches": (
        expected_lead != df["expected_lead_time_days"]
    ).sum(),

    "Actual lead time mismatches": (
        actual_lead[received] !=
        df.loc[received, "actual_lead_time_days"]
    ).sum(),

    "Delivery delay mismatches": (
        delay[received] != df.loc[received, "delay_days"]
    ).sum(),

    "On-time delivery mismatches": (
        df.loc[received, "is_on_time"] !=
        (actual[received] <= expected[received])
    ).fillna(True).sum(),

    "Unexpected delivery metrics": (
        df.loc[~received, [
            "actual_lead_time_days",
            "delay_days",
            "is_on_time"
        ]].notna().sum().sum()
    )
}

print("PROCUREMENT LIFECYCLE VALIDATION")
print("-" * 60)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Procurement lifecycle validation failed.")

print("\nAll procurement lifecycle checks passed.")
