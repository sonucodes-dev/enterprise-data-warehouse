import pandas as pd
from decimal import Decimal

from src.utils.synthetic_config import load_synthetic_config

config = load_synthetic_config()

df = pd.read_csv(
    config["datasets"]["finance"]["output"],
    dtype="string"
)

df["amount"] = df["amount"].map(Decimal)
df["signed_amount"] = df["signed_amount"].map(Decimal)

income = df.loc[df["account_type"] == "INCOME", "amount"].sum()
expenses = df.loc[df["account_type"] == "EXPENSE", "amount"].sum()

print("FINANCIAL PERFORMANCE SUMMARY")
print("-" * 65)

print(f"Total transactions: {len(df):,}")
print(f"Income transactions: {(df['account_type'] == 'INCOME').sum():,}")
print(f"Expense transactions: {(df['account_type'] == 'EXPENSE').sum():,}")
print(f"Total other income: GBP {income:,.2f}")
print(f"Total expenses: GBP {expenses:,.2f}")
print(f"Net financial movement: GBP {income - expenses:,.2f}")

print("\nTRANSACTION CATEGORY SUMMARY")
print("-" * 65)

category_summary = df.groupby("transaction_type").agg(
    transactions=("transaction_id", "count"),
    total_amount=("amount", "sum"),
    net_amount=("signed_amount", "sum")
)

print(category_summary.to_string())

print("\nDEPARTMENT EXPENSE SUMMARY")
print("-" * 65)

department_summary = (
    df[df["account_type"] == "EXPENSE"]
    .groupby("department")["amount"]
    .sum()
    .sort_values(ascending=False)
)

print(department_summary.to_string())
