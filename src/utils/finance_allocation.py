from src.utils.synthetic_config import load_synthetic_config
from src.utils.finance_references import load_shipping_expenses
from src.utils.inventory_finance_references import load_inventory_losses


def get_finance_allocation():
    config = load_synthetic_config()

    target = config["datasets"]["finance"]["records"]

    shipping_count = len(load_shipping_expenses())
    loss_count = len(load_inventory_losses())

    remaining = target - shipping_count - loss_count

    if remaining < 0:
        raise ValueError("Linked expenses exceed target record count.")

    allocation = {
        "SHIPPING_EXPENSE": shipping_count,
        "INVENTORY_LOSS": loss_count,
        "WAREHOUSE_EXPENSE": remaining * 20 // 60,
        "MARKETING_EXPENSE": remaining * 15 // 60,
        "ADMIN_EXPENSE": remaining * 10 // 60,
        "PAYMENT_PROCESSING_FEE": remaining * 10 // 60
    }

    allocation["OTHER_INCOME"] = target - sum(allocation.values())

    return allocation


if __name__ == "__main__":
    allocation = get_finance_allocation()

    print("FINANCIAL TRANSACTION ALLOCATION")
    print("-" * 55)

    for category, count in allocation.items():
        print(f"{category:<30} | {count:>8,}")

    print("-" * 55)
    print(f"Total financial records: {sum(allocation.values()):,}")
