FINANCE_ACCOUNTS = {
    "SHIPPING_EXPENSE": ("5001", "Logistics", "EXPENSE"),
    "WAREHOUSE_EXPENSE": ("5002", "Operations", "EXPENSE"),
    "MARKETING_EXPENSE": ("5003", "Marketing", "EXPENSE"),
    "ADMIN_EXPENSE": ("5004", "Administration", "EXPENSE"),
    "PAYMENT_PROCESSING_FEE": ("5005", "Finance", "EXPENSE"),
    "INVENTORY_LOSS": ("5006", "Operations", "EXPENSE"),
    "OTHER_INCOME": ("4001", "Finance", "INCOME")
}


def get_finance_accounts():
    return {
        category: {
            "account_code": account[0],
            "department": account[1],
            "account_type": account[2],
            "data_origin": "synthetic"
        }
        for category, account in FINANCE_ACCOUNTS.items()
    }


if __name__ == "__main__":
    accounts = get_finance_accounts()

    print("FINANCIAL ACCOUNT MASTER")
    print("-" * 75)

    for category, account in accounts.items():
        print(
            f"{account['account_code']} | "
            f"{category:<25} | "
            f"{account['department']:<15} | "
            f"{account['account_type']}"
        )

    print(f"\nTotal financial accounts: {len(accounts)}")
    print("Financial account mapping initialized successfully.")
