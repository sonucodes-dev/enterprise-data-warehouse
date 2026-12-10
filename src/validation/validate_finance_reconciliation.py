import pandas as pd
from decimal import Decimal

from src.utils.synthetic_config import load_synthetic_config
from src.utils.finance_references import load_shipping_expenses
from src.utils.inventory_finance_references import load_inventory_losses

config = load_synthetic_config()

df = pd.read_csv(
    config["datasets"]["finance"]["output"],
    dtype="string"
)

shipping = {
    r["shipment_id"]: Decimal(str(r["shipping_cost_gbp"]))
    for r in load_shipping_expenses()
}

losses = {
    r["movement_id"]: Decimal(str(r["loss_amount_gbp"]))
    for r in load_inventory_losses()
}

shipping_records = df[df["transaction_type"] == "SHIPPING_EXPENSE"]
loss_records = df[df["transaction_type"] == "INVENTORY_LOSS"]

standalone = df[
    ~df["transaction_type"].isin(["SHIPPING_EXPENSE", "INVENTORY_LOSS"])
]

checks = {
    "Missing shipping references": len(
        set(shipping) - set(shipping_records["reference_id"])
    ),

    "Missing inventory loss references": len(
        set(losses) - set(loss_records["reference_id"])
    ),

    "Duplicate shipping references": (
        shipping_records["reference_id"].duplicated().sum()
    ),

    "Duplicate inventory loss references": (
        loss_records["reference_id"].duplicated().sum()
    ),

    "Shipping amount mismatches": sum(
        Decimal(r.amount) != shipping.get(r.reference_id)
        for r in shipping_records.itertuples()
    ),

    "Inventory loss amount mismatches": sum(
        Decimal(r.amount) != losses.get(r.reference_id)
        for r in loss_records.itertuples()
    ),

    "Invalid shipping reference types": (
        shipping_records["reference_type"] != "SHIPMENT"
    ).fillna(True).sum(),

    "Invalid inventory reference types": (
        loss_records["reference_type"] != "INVENTORY"
    ).fillna(True).sum(),

    "Invalid standalone references": (
        standalone["reference_id"].notna()
        | (standalone["reference_type"] != "STANDALONE").fillna(True)
    ).sum()
}

print("FINANCIAL EXPENSE RECONCILIATION")
print("-" * 60)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Financial reconciliation failed.")

print(f"\nShipping expenses: GBP {sum(shipping.values()):,.2f}")
print(f"Inventory losses: GBP {sum(losses.values()):,.2f}")
print(f"Total linked expenses: GBP {sum(shipping.values()) + sum(losses.values()):,.2f}")

print("\nAll financial reconciliation checks passed.")
