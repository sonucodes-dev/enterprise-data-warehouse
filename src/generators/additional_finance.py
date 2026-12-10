from decimal import Decimal

from src.generators.finance_master import get_finance_accounts
from src.generators.warehouse_master import get_warehouses
from src.utils.finance_allocation import get_finance_allocation
from src.utils.finance_rules import load_finance_rules
from src.utils.synthetic_helpers import (
    create_random_generator,
    get_date_range,
    random_date
)


def generate_additional_finance():
    rules = load_finance_rules()
    allocation = get_finance_allocation()
    accounts = get_finance_accounts()
    warehouses = get_warehouses()

    rng = create_random_generator(offset=900)
    start, end = get_date_range()

    for category, count in allocation.items():

        if category in ["SHIPPING_EXPENSE", "INVENTORY_LOSS"]:
            continue

        account = accounts[category]
        minimum, maximum = rules["amount_ranges"][category]

        for _ in range(count):

            amount = Decimal(
                rng.randint(
                    int(Decimal(str(minimum)) * 100),
                    int(Decimal(str(maximum)) * 100)
                )
            ) / Decimal("100")

            amount = amount.quantize(Decimal("0.01"))

            yield {
                "transaction_date": random_date(
                    rng, start, end
                ).isoformat(),
                "transaction_type": category,
                "account_code": account["account_code"],
                "department": account["department"],
                "account_type": account["account_type"],
                "warehouse_id": (
                    rng.choice(warehouses)["warehouse_id"]
                    if category == "WAREHOUSE_EXPENSE"
                    else None
                ),
                "reference_type": "STANDALONE",
                "reference_id": None,
                "amount": amount,
                "signed_amount": (
                    amount
                    if account["account_type"] == "INCOME"
                    else -amount
                ),
                "currency": rules["currency"],
                "data_origin": "synthetic"
            }


if __name__ == "__main__":
    from collections import Counter

    records = list(generate_additional_finance())

    print("ADDITIONAL FINANCIAL TRANSACTIONS")
    print("-" * 55)

    print(f"Total records: {len(records):,}")

    distribution = Counter(
        r["transaction_type"] for r in records
    )

    for category, count in distribution.items():
        print(f"{category:<30} | {count:>8,}")

    print("\nSample records:")

    for record in records[:3]:
        print(record)
