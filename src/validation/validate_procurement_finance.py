from decimal import Decimal

import pandas as pd

from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()

df = pd.read_csv(
    config["datasets"]["procurement"]["output"],
    dtype="string"
)

money_columns = [
    "unit_cost",
    "ordered_value",
    "received_value",
    "rejected_value",
    "accepted_value",
    "outstanding_value"
]

quantity_columns = [
    "ordered_quantity",
    "received_quantity",
    "rejected_quantity",
    "accepted_quantity",
    "outstanding_quantity"
]

for column in money_columns:
    df[column] = df[column].map(Decimal)

for column in quantity_columns:
    df[column] = df[column].astype(int)

checks = {}

for prefix in [
    "ordered",
    "received",
    "rejected",
    "accepted",
    "outstanding"
]:
    expected = (
        df[f"{prefix}_quantity"] * df["unit_cost"]
    )

    checks[f"{prefix.title()} value mismatches"] = (
        df[f"{prefix}_value"] != expected
    ).sum()

checks["Received value reconciliation failures"] = (
    df["received_value"] !=
    df["accepted_value"] + df["rejected_value"]
).sum()

checks["Negative monetary values"] = sum(
    (df[column] < 0).sum()
    for column in money_columns
)

checks["Invalid monetary precision"] = sum(
    df[column].map(
        lambda value: value != value.quantize(Decimal("0.01"))
    ).sum()
    for column in money_columns
)

print("PROCUREMENT FINANCIAL VALIDATION")
print("-" * 60)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Procurement financial validation failed.")

print("\nAll procurement financial checks passed.")
