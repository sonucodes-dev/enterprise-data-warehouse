from sqlalchemy import text
from src.utils.database import get_engine


def load_shipment_orders():
    engine = get_engine()

    query = text("""
        SELECT
            invoice_no,
            MIN(invoice_date::TIMESTAMP) AS order_date,
            MIN(customer_id::INTEGER) AS customer_id,
            MIN(country) AS destination_country,
            SUM(quantity::INTEGER) AS total_units
        FROM bronze.raw_retail_transactions
        WHERE invoice_no ~ '^[0-9]+$'
          AND stock_code ~ '^[0-9]'
          AND quantity::INTEGER > 0
          AND unit_price::NUMERIC > 0
          AND customer_id IS NOT NULL
        GROUP BY invoice_no
        HAVING COUNT(DISTINCT customer_id) = 1
           AND COUNT(DISTINCT country) = 1
        ORDER BY invoice_no
    """)

    try:
        with engine.connect() as conn:
            return [dict(row) for row in conn.execute(query).mappings()]
    finally:
        engine.dispose()


if __name__ == "__main__":
    orders = load_shipment_orders()

    print("SHIPMENT ORDER REFERENCE DATA")
    print("-" * 50)
    print(f"Eligible orders: {len(orders):,}")

    print("\nSample eligible orders:")

    for order in orders[:5]:
        print(order)
