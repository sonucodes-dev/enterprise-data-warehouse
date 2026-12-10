import pandas as pd
import numpy as np

from src.utils.synthetic_config import load_synthetic_config
from src.utils.procurement_rules import load_procurement_rules

config = load_synthetic_config()
rules = load_procurement_rules()

df = pd.read_csv(config["datasets"]["procurement"]["output"])

ordered = df["ordered_quantity"]
received = df["received_quantity"]
rejected = df["rejected_quantity"]
accepted = df["accepted_quantity"]
outstanding = df["outstanding_quantity"]
status = df["order_status"]

expected_outstanding = np.where(
    status == "CANCELLED",
    0,
    ordered - received
)

checks = {
    "Invalid received quantities": (
        (received < 0) | (received > ordered)
    ).sum(),

    "Invalid rejected quantities": (
        (rejected < 0) | (rejected > received)
    ).sum(),

    "Accepted quantity mismatches": (
        accepted != received - rejected
    ).sum(),

    "Outstanding quantity mismatches": (
        outstanding != expected_outstanding
    ).sum(),

    "Invalid received orders": (
        (status == "RECEIVED") & (received != ordered)
    ).sum(),

    "Invalid partially received orders": (
        (status == "PARTIALLY_RECEIVED")
        & ((received <= 0) | (received >= ordered))
    ).sum(),

    "Invalid pending or cancelled orders": (
        status.isin(["PENDING", "CANCELLED"])
        & (received != 0)
    ).sum(),

    "Fulfillment rate mismatches": (
        ~np.isclose(
            df["fulfillment_rate"],
            received / ordered,
            atol=0.000050001,
            rtol=0
        )
    ).sum(),

    "Rejection rate mismatches": (
        ~np.isclose(
            df["rejection_rate"],
            rejected / received.replace(0, np.nan),
            atol=0.000050001,
            rtol=0,
            equal_nan=True
        )
    ).sum(),

    "Excessive rejection rates": (
        df["rejection_rate"]
        > rules["quality"]["maximum_rejection_rate"]
    ).sum()
}

print("PROCUREMENT QUANTITY VALIDATION")
print("-" * 60)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Procurement quantity validation failed.")

print("\nAll procurement quantity checks passed.")

