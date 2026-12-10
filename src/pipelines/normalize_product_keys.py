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

statements = []

for table in TABLES:
    statements.append(f"""
ALTER TABLE silver.{table}
ADD COLUMN IF NOT EXISTS normalized_stock_code TEXT
GENERATED ALWAYS AS (TRIM(stock_code)) STORED;
""")

    statements.append(f"""
CREATE INDEX IF NOT EXISTS idx_{table}_normalized_stock_code
ON silver.{table}(normalized_stock_code);
""")

statements.append("""
CREATE OR REPLACE VIEW silver.v_opening_inventory_normalized AS
SELECT
    warehouse_id,
    normalized_stock_code AS stock_code,
    snapshot_date,
    SUM(opening_quantity) AS opening_quantity,
    COUNT(*) AS source_record_count,
    ARRAY_AGG(source_raw_id ORDER BY source_raw_id) AS source_raw_ids,
    data_origin
FROM silver.opening_inventory
GROUP BY
    warehouse_id,
    normalized_stock_code,
    snapshot_date,
    data_origin;
""")

output = ROOT / "warehouse/ddl/08_normalize_product_keys.sql"

output.write_text(
    "BEGIN;\n"
    + "\n".join(statements)
    + "\nCOMMIT;\n",
    encoding="utf-8"
)

print("COLLISION-SAFE PRODUCT STANDARDIZATION")
print("-" * 70)

try:
    with engine.begin() as connection:

        for statement in statements:
            connection.execute(text(statement))

        for table in TABLES:
            count = connection.execute(text(f"""
                SELECT COUNT(*)
                FROM silver.{table}
                WHERE stock_code IS DISTINCT FROM normalized_stock_code
            """)).scalar_one()

            print(
                f"{table:<25} "
                f"{count:>5} normalized references"
            )

        raw = connection.execute(text("""
            SELECT COUNT(*), SUM(opening_quantity)
            FROM silver.opening_inventory
        """)).one()

        normalized = connection.execute(text("""
            SELECT COUNT(*), SUM(opening_quantity)
            FROM silver.v_opening_inventory_normalized
        """)).one()

        print("\nOPENING INVENTORY RECONCILIATION")
        print("-" * 70)

        print(f"Original records: {raw[0]:,}")
        print(f"Normalized records: {normalized[0]:,}")
        print(f"Original units: {raw[1]:,}")
        print(f"Normalized units: {normalized[1]:,}")

        if raw[1] != normalized[1]:
            raise ValueError("Opening inventory quantity mismatch.")

        print("Opening inventory quantity reconciliation: PASSED")

finally:
    engine.dispose()


path = ROOT / "warehouse/queries/02_validate_silver_relationships.sql"
content = path.read_text(encoding="utf-8-sig")

replacements = {
    "p.stock_code = i.stock_code":
        "p.stock_code = i.normalized_stock_code",

    "r.stock_code = p.stock_code":
        "r.stock_code = p.normalized_stock_code",

    "p.stock_code = m.stock_code":
        "p.stock_code = m.normalized_stock_code"
}

for old, new in replacements.items():
    if old in content:
        content = content.replace(old, new)

path.write_text(content, encoding="utf-8")

print("\nRelationship validation SQL updated.")
print(f"DDL saved: {output}")
print("Product standardization completed successfully.")
