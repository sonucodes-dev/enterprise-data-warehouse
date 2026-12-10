import pandas as pd
from decimal import Decimal

from src.utils.synthetic_config import load_synthetic_config
from src.utils.finance_rules import load_finance_rules
from src.utils.synthetic_helpers import get_date_range

config = load_synthetic_config()
rules = load_finance_rules()
start, end = get_date_range()

df = pd.read_csv(
    config["datasets"]["finance"]["output"],
    dtype={
        "account_code": str,
        "warehouse_id": "string",
        "reference_id": "string",
        "amount": str,
        "signed_amount": str
    }
)

required_columns = [
    "transaction_id",
    "transaction_date",
    "transaction_type",
    "account_code",
    "department",
    "account_type",
    "reference_type",
    "amount",
    "signed_amount",
    "currency",
    "data_origin"
]

amounts = df["amount"].map(Decimal)
signed = df["signed_amount"].map(Decimal)
dates = pd.to_datetime(df["transaction_date"], errors="coerce")

checks = {
    "Record count mismatch": abs(
        len(df) - config["datasets"]["finance"]["records"]
    ),
    "Duplicate transaction IDs": df["transaction_id"].duplicated().sum(),
    "Missing mandatory values": df[required_columns].isna().sum().sum(),
    "Invalid amounts": (amounts <= 0).sum(),
    "Invalid transaction types": (
        ~df["transaction_type"].isin(rules["transaction_types"])
    ).sum(),
    "Invalid account types": (
        ~df["account_type"].isin(["INCOME", "EXPENSE"])
    ).sum(),
    "Invalid transaction dates": (
        ~dates.between(pd.Timestamp(start), pd.Timestamp(end))
    ).sum(),
    "Invalid expense signs": (
        (df["account_type"] == "EXPENSE") & (signed != -amounts)
    ).sum(),
    "Invalid income signs": (
        (df["account_type"] == "INCOME") & (signed != amounts)
    ).sum(),
    "Invalid currencies": (df["currency"] != "GBP").sum(),
    "Invalid data origins": (df["data_origin"] != "synthetic").sum()
}

print("FINANCIAL DATA QUALITY REPORT")
print("-" * 60)
print(f"Total records: {len(df):,}")

for name, errors in checks.items():
    print(f"{name}: {errors}")

print("\nTransaction distribution:")
print(df["transaction_type"].value_counts().to_string())

if any(checks.values()):
    raise ValueError("Financial data quality validation failed.")

print("\nAll financial data quality checks passed.")

