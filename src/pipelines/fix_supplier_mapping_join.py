from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]

path = ROOT / "warehouse/queries/02_validate_silver_relationships.sql"

content = path.read_text(encoding="utf-8-sig")

old = """ON p.stock_code = m.normalized_stock_code
        AND p.supplier_id = m.supplier_id"""

alternative = """ON p.stock_code = m.stock_code
        AND p.supplier_id = m.supplier_id"""

new = """ON p.normalized_stock_code = m.normalized_stock_code
        AND p.stock_code = m.stock_code
        AND p.supplier_id = m.supplier_id"""

if old in content:
    content = content.replace(old, new, 1)
elif alternative in content:
    content = content.replace(alternative, new, 1)
elif new in content:
    print("Supplier mapping join already corrected.")
else:
    raise ValueError("Expected supplier mapping join not found.")

path.write_text(content, encoding="utf-8")

print("Procurement supplier mapping join corrected.")
print("Original source identifiers preserved.")
print("Normalized product identifiers enforced.")
print("Validation SQL updated successfully.")
