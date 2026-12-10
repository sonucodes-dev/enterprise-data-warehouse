from src.utils.reference_data import load_reference_data
from src.utils.synthetic_helpers import create_random_generator
from src.generators.supplier_master import get_suppliers


def generate_product_supplier_mapping():
    rng = create_random_generator(offset=1000)

    products = load_reference_data()["products"]
    suppliers = get_suppliers()

    for product in products:
        supplier_count = rng.randint(1, 3)
        selected = rng.sample(suppliers, supplier_count)

        for rank, supplier in enumerate(selected, start=1):
            yield {
                "stock_code": product,
                "supplier_id": supplier["supplier_id"],
                "supplier_rank": rank,
                "is_primary_supplier": rank == 1,
                "lead_time_days": supplier["lead_time_days"],
                "data_origin": "synthetic"
            }


if __name__ == "__main__":
    records = list(generate_product_supplier_mapping())

    print("PRODUCT-SUPPLIER MAPPING")
    print("-" * 55)

    print(f"Total mappings: {len(records):,}")
    print(f"Unique products: {len(set(r['stock_code'] for r in records)):,}")
    print(f"Unique suppliers: {len(set(r['supplier_id'] for r in records)):,}")
    print(f"Primary suppliers assigned: {sum(r['is_primary_supplier'] for r in records):,}")

    print("\nSample mappings:")

    for record in records[:5]:
        print(record)

    print("\nProduct-supplier mapping generated successfully.")
