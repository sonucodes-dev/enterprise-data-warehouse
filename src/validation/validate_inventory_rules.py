import pandas as pd

from src.utils.synthetic_config import load_synthetic_config
from src.utils.reference_data import load_reference_data
from src.generators.warehouse_master import get_warehouses
from src.utils.synthetic_helpers import get_date_range

config = load_synthetic_config()
df = pd.read_csv(
    config["datasets"]["inventory"]["output"],
    dtype={"stock_code": str}
)

products = set(load_reference_data()["products"])
warehouses = {w["warehouse_id"] for w in get_warehouses()}
start, end = get_date_range()

dates = pd.to_datetime(df["movement_date"], errors="coerce")

checks = {
    "Invalid product references": (~df["stock_code"].isin(products)).sum(),
    "Invalid warehouse references": (~df["warehouse_id"].isin(warehouses)).sum(),
    "Invalid movement dates": (~dates.between(pd.Timestamp(start), pd.Timestamp(end))).sum(),
    "Invalid receipt or return quantities": (
        df["movement_type"].isin(["RECEIPT", "RETURN"]) &
        (df["quantity_change"] <= 0)
    ).sum(),
    "Invalid sale or damage quantities": (
        df["movement_type"].isin(["SALE", "DAMAGE"]) &
        (df["quantity_change"] >= 0)
    ).sum(),
    "Invalid currencies": (df["currency"] != "GBP").sum()
}

print("INVENTORY BUSINESS RULE VALIDATION")
print("-" * 45)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Inventory business rule validation failed.")

print("\nAll inventory business rule checks passed.")
