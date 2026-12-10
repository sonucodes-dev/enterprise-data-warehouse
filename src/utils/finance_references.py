import pandas as pd

from src.utils.synthetic_config import load_synthetic_config


def load_shipping_expenses():
    config = load_synthetic_config()

    df = pd.read_csv(
        config["datasets"]["shipments"]["output"],
        dtype={"invoice_no": str}
    )

    delivered = df[df["event_type"] == "DELIVERED"].copy()

    columns = [
        "shipment_id",
        "invoice_no",
        "warehouse_id",
        "carrier_id",
        "event_timestamp",
        "shipping_cost_gbp"
    ]

    expenses = delivered[columns].sort_values("shipment_id")

    if expenses["shipment_id"].duplicated().any():
        raise ValueError("Duplicate shipment financial references.")

    return expenses.to_dict("records")


if __name__ == "__main__":
    expenses = load_shipping_expenses()

    print("SHIPPING FINANCIAL REFERENCES")
    print("-" * 55)
    print(f"Shipment references: {len(expenses):,}")

    total = sum(r["shipping_cost_gbp"] for r in expenses)

    print(f"Total shipping expenses: GBP {total:,.2f}")

    print("\nSample financial references:")

    for record in expenses[:3]:
        print(record)
