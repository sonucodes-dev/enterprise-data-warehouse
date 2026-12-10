from sqlalchemy import text
from src.utils.database import get_engine


def load_reference_data():
    engine = get_engine()

    try:
        with engine.connect() as conn:
            products = conn.execute(text("""
                SELECT DISTINCT stock_code
                FROM bronze.raw_retail_transactions
                WHERE stock_code ~ '^[0-9]'
                ORDER BY stock_code
            """)).scalars().all()

            customers = conn.execute(text("""
                SELECT DISTINCT customer_id::INTEGER
                FROM bronze.raw_retail_transactions
                WHERE customer_id IS NOT NULL
                ORDER BY customer_id::INTEGER
            """)).scalars().all()

            countries = conn.execute(text("""
                SELECT DISTINCT country
                FROM bronze.raw_retail_transactions
                WHERE country IS NOT NULL
                ORDER BY country
            """)).scalars().all()

        return {
            "products": products,
            "customers": customers,
            "countries": countries
        }

    finally:
        engine.dispose()


if __name__ == "__main__":
    references = load_reference_data()

    print("Enterprise reference data loaded successfully.")

    for name, values in references.items():
        print(f"{name.capitalize()}: {len(values):,}")

    print("Sample products:", references["products"][:5])
    print("Sample customers:", references["customers"][:5])
