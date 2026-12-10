import pandas as pd

from src.utils.synthetic_config import load_synthetic_config
from src.utils.procurement_suppliers import load_supplier_catalog
from src.generators.supplier_master import get_suppliers
from src.generators.warehouse_master import get_warehouses

config = load_synthetic_config()

df = pd.read_csv(
    config["datasets"]["procurement"]["output"],
    dtype={
        "stock_code": "string",
        "supplier_id": "string",
        "warehouse_id": "string"
    }
)

catalog = load_supplier_catalog()

suppliers = {
    s["supplier_id"]: s
    for s in get_suppliers()
}

warehouses = {
    w["warehouse_id"]
    for w in get_warehouses()
}

relationships = {
    (product, supplier["supplier_id"]): supplier
    for product, candidates in catalog.items()
    for supplier in candidates
}

checks = {
    "Invalid product references": (
        ~df["stock_code"].isin(catalog.keys())
    ).sum(),

    "Invalid supplier references": (
        ~df["supplier_id"].isin(suppliers.keys())
    ).sum(),

    "Invalid warehouse references": (
        ~df["warehouse_id"].isin(warehouses)
    ).sum(),

    "Invalid product-supplier relationships": 0,

    "Supplier rank mismatches": 0,

    "Supplier lead time mismatches": 0
}

for row in df.itertuples(index=False):
    relationship = relationships.get(
        (row.stock_code, row.supplier_id)
    )

    if relationship is None:
        checks["Invalid product-supplier relationships"] += 1
        continue

    if row.supplier_rank != relationship["supplier_rank"]:
        checks["Supplier rank mismatches"] += 1

    if (
        row.expected_lead_time_days
        != relationship["lead_time_days"]
    ):
        checks["Supplier lead time mismatches"] += 1

print("PROCUREMENT REFERENCE VALIDATION")
print("-" * 60)

print(f"Purchase orders validated: {len(df):,}")
print(f"Available products: {len(catalog):,}")
print(f"Available suppliers: {len(suppliers):,}")
print(f"Available warehouses: {len(warehouses):,}")
print(f"Valid supplier relationships: {len(relationships):,}")

print("\nVALIDATION RESULTS")
print("-" * 60)

for name, errors in checks.items():
    print(f"{name}: {errors}")

if any(checks.values()):
    raise ValueError("Procurement reference validation failed.")

print("\nAll procurement reference checks passed.")
