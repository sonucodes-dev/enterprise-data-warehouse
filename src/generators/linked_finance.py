from decimal import Decimal

from src.generators.finance_master import get_finance_accounts
from src.utils.finance_references import load_shipping_expenses
from src.utils.inventory_finance_references import load_inventory_losses


def generate_linked_expenses():
    accounts = get_finance_accounts()

    sources = [
        (
            "SHIPPING_EXPENSE",
            load_shipping_expenses(),
            "shipment_id",
            "event_timestamp",
            "shipping_cost_gbp",
            "SHIPMENT"
        ),
        (
            "INVENTORY_LOSS",
            load_inventory_losses(),
            "movement_id",
            "movement_date",
            "loss_amount_gbp",
            "INVENTORY"
        )
    ]

    for category, records, id_field, date_field, amount_field, source in sources:
        account = accounts[category]

        for record in records:
            amount = Decimal(str(record[amount_field])).quantize(
                Decimal("0.01")
            )

            yield {
                "transaction_date": record[date_field][:10],
                "transaction_type": category,
                "account_code": account["account_code"],
                "department": account["department"],
                "account_type": "EXPENSE",
                "warehouse_id": record["warehouse_id"],
                "reference_type": source,
                "reference_id": record[id_field],
                "amount": amount,
                "signed_amount": -amount,
                "currency": "GBP",
                "data_origin": "synthetic"
            }


if __name__ == "__main__":
    records = list(generate_linked_expenses())

    print("LINKED FINANCIAL EXPENSES")
    print("-" * 55)

    print(f"Total records: {len(records):,}")
    print(f"Total expenses: GBP {sum(r['amount'] for r in records):,.2f}")

    print("\nSample financial records:")

    for record in records[:3]:
        print(record)
