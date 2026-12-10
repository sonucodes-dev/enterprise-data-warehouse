import pandas as pd

from src.utils.synthetic_config import load_synthetic_config
from src.utils.shipment_orders import load_shipment_orders
from src.generators.warehouse_master import get_warehouses
from src.generators.carrier_master import get_carriers

config = load_synthetic_config()

df = pd.read_csv(
    config["datasets"]["shipments"]["output"],
    dtype={"invoice_no": str}
)

orders = pd.DataFrame(load_shipment_orders())

warehouses = {w["warehouse_id"] for w in get_warehouses()}
carriers = {c["carrier_id"] for c in get_carriers()}

shipments = df[df["event_type"] == "CREATED"].copy()

merged = shipments.merge(
    orders,
    on="invoice_no",
    how="left",
    suffixes=("_shipment", "_order"),
    validate="many_to_one",
    indicator=True
)

checks = {
    "Invalid invoice references": (
        ~df["invoice_no"].isin(orders["invoice_no"])
    ).sum(),

    "Invalid warehouse references": (
        ~df["warehouse_id"].isin(warehouses)
    ).sum(),

    "Invalid carrier references": (
        ~df["carrier_id"].isin(carriers)
    ).sum(),

    "Customer ID mismatches": (
        merged["customer_id_shipment"] != merged["customer_id_order"]
    ).sum(),

    "Destination country mismatches": (
        merged["destination_country_shipment"]
        != merged["destination_country_order"]
    ).sum(),

    "Order quantity mismatches": (
        merged["total_units_shipment"] != merged["total_units_order"]
    ).sum(),

    "Order timestamp mismatches": (
        pd.to_datetime(merged["event_timestamp"])
        != pd.to_datetime(merged["order_date"])
    ).sum(),

    "Duplicate shipment invoice assignments": (
        shipments["invoice_no"].duplicated().sum()
    )
}

print("SHIPMENT REFERENTIAL INTEGRITY")
print("-" * 55)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Shipment referential integrity validation failed.")

print("\nAll shipment referential integrity checks passed.")
