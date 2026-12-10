from pathlib import Path

from sqlalchemy import text

from src.utils.database import get_engine

ROOT = Path(__file__).resolve().parents[2]

TABLES = [
    "inventory",
    "opening_inventory",
    "procurement",
    "product_suppliers"
]

engine = get_engine()

print("SILVER PRODUCT CODE STANDARDIZATION")
print("-" * 65)

total_updated = 0

try:
    with engine.begin() as connection:
        for table in TABLES:
            result = connection.execute(text(f"""
                UPDATE silver.{table}
                SET stock_code = TRIM(stock_code)
                WHERE stock_code IS DISTINCT FROM TRIM(stock_code)
            """))

            total_updated += result.rowcount

            print(
                f"{table:<25} "
                f"{result.rowcount:>5} records corrected"
            )

    print("-" * 65)
    print(f"Total records corrected: {total_updated}")

finally:
    engine.dispose()


pipeline = ROOT / "src/pipelines/synthetic_silver_transformation.py"

content = pipeline.read_text(encoding="utf-8-sig")

old = '''if data_type == "TEXT":
                    expressions.append(identifier)'''

new = '''if column == "stock_code":
                    expressions.append(f"TRIM({identifier})")
                elif data_type == "TEXT":
                    expressions.append(identifier)'''

if old in content:
    content = content.replace(old, new, 1)
    pipeline.write_text(content, encoding="utf-8")
    print("Transformation pipeline updated.")
elif new in content:
    print("Transformation pipeline already updated.")
else:
    raise ValueError("Transformation code pattern not found.")


validator = ROOT / "src/validation/validate_synthetic_silver.py"

content = validator.read_text(encoding="utf-8-sig")

old = '''if data_type == "TEXT":
                        expected = f"b.{identifier}"'''

new = '''if column == "stock_code":
                        expected = f"TRIM(b.{identifier})"
                    elif data_type == "TEXT":
                        expected = f"b.{identifier}"'''

if old in content:
    content = content.replace(old, new, 1)
    validator.write_text(content, encoding="utf-8")
    print("Reconciliation validator updated.")
elif new in content:
    print("Reconciliation validator already updated.")
else:
    raise ValueError("Validation code pattern not found.")

print("Product code standardization completed successfully.")
