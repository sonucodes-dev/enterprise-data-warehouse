import pandas as pd

from src.generators.finance_master import get_finance_accounts
from src.generators.warehouse_master import get_warehouses
from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()
accounts = get_finance_accounts()

df = pd.read_csv(
    config["datasets"]["finance"]["output"],
    dtype="string"
)

warehouses = {w["warehouse_id"] for w in get_warehouses()}

expected_codes = df["transaction_type"].map(
    {k: v["account_code"] for k, v in accounts.items()}
)

expected_departments = df["transaction_type"].map(
    {k: v["department"] for k, v in accounts.items()}
)

expected_types = df["transaction_type"].map(
    {k: v["account_type"] for k, v in accounts.items()}
)

warehouse_required = df["transaction_type"].isin([
    "SHIPPING_EXPENSE",
    "INVENTORY_LOSS",
    "WAREHOUSE_EXPENSE"
])

checks = {
    "Invalid account codes": (
        df["account_code"] != expected_codes
    ).fillna(True).sum(),

    "Invalid department mappings": (
        df["department"] != expected_departments
    ).fillna(True).sum(),

    "Invalid account classifications": (
        df["account_type"] != expected_types
    ).fillna(True).sum(),

    "Invalid warehouse references": (
        df["warehouse_id"].notna()
        & ~df["warehouse_id"].isin(warehouses)
    ).sum(),

    "Missing required warehouse IDs": (
        warehouse_required & df["warehouse_id"].isna()
    ).sum(),

    "Unexpected warehouse assignments": (
        ~warehouse_required & df["warehouse_id"].notna()
    ).sum()
}

print("FINANCIAL ACCOUNT VALIDATION")
print("-" * 55)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Financial account validation failed.")

print("\nAll financial account checks passed.")
