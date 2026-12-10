from src.utils.reference_data import load_reference_data
from src.utils.inventory_rules import load_inventory_rules
from src.utils.synthetic_helpers import create_random_generator
from src.generators.warehouse_master import get_warehouses


def generate_opening_inventory():
    rules = load_inventory_rules()
    products = load_reference_data()["products"]
    warehouses = get_warehouses()
    rng = create_random_generator(offset=400)

    opening_units = rules["opening_stock_per_product"]

    if opening_units <= 0:
        raise ValueError("Opening stock must be positive.")

    records = []

    for warehouse in warehouses:
        capacity = warehouse["capacity"]

        max_products = min(
            len(products),
            (capacity // 2) // opening_units
        )

        selected_products = rng.sample(products, max_products)

        for product in sorted(selected_products):
            records.append({
                "warehouse_id": warehouse["warehouse_id"],
                "stock_code": product,
                "opening_quantity": opening_units,
                "data_origin": "synthetic"
            })

    return records


if __name__ == "__main__":
    records = generate_opening_inventory()

    print("OPENING INVENTORY SUMMARY")
    print("-" * 60)

    for warehouse in get_warehouses():
        wid = warehouse["warehouse_id"]

        units = sum(
            r["opening_quantity"]
            for r in records
            if r["warehouse_id"] == wid
        )

        capacity = warehouse["capacity"]

        print(
            f"{wid} | Stock: {units:,} | "
            f"Capacity: {capacity:,} | "
            f"Utilization: {units / capacity:.1%}"
        )

    print(f"\nTotal product-warehouse records: {len(records):,}")
    print(f"Total opening units: {sum(r['opening_quantity'] for r in records):,}")
