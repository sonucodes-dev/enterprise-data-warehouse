from datetime import timedelta

from src.utils.synthetic_config import load_synthetic_config
from src.utils.procurement_rules import load_procurement_rules
from src.utils.procurement_suppliers import (
    load_supplier_catalog,
    select_supplier
)
from src.utils.synthetic_helpers import (
    create_random_generator,
    get_date_range,
    random_date
)
from src.generators.warehouse_master import get_warehouses
from src.generators.procurement_lifecycle import generate_procurement_timeline
from src.generators.procurement_quantities import generate_procurement_quantities
from src.generators.procurement_costs import calculate_procurement_costs


def generate_procurement_records(count=None):
    config = load_synthetic_config()
    rules = load_procurement_rules()

    if count is None:
        count = config["datasets"]["procurement"]["records"]

    rng = create_random_generator(offset=1500)
    start, end = get_date_range()

    catalog = load_supplier_catalog()
    products = sorted(catalog)
    warehouses = get_warehouses()

    statuses = list(rules["purchase_order_status"])
    weights = list(rules["purchase_order_status"].values())

    for i in range(1, count + 1):
        product = rng.choice(products)
        supplier = select_supplier(product, catalog, rng)
        warehouse = rng.choice(warehouses)

        status = rng.choices(
            statuses,
            weights=weights,
            k=1
        )[0]

        cutoff = end - timedelta(
            days=supplier["lead_time_days"]
            + rules["delivery"]["late_days_max"]
        )

        order_date = random_date(rng, start, cutoff)

        timeline = generate_procurement_timeline(
            order_date, supplier, status, rng, rules
        )

        quantities = generate_procurement_quantities(
            status, rng, rules
        )

        costs = calculate_procurement_costs(
            quantities, rng, rules
        )

        yield {
            "purchase_order_id": f"PO{i:09d}",
            "stock_code": product,
            "supplier_id": supplier["supplier_id"],
            "warehouse_id": warehouse["warehouse_id"],
            "supplier_rank": supplier["supplier_rank"],
            "order_status": status,
            **timeline,
            **quantities,
            **costs,
            "payment_terms_days": rng.choice(
                rules["payment_terms"]
            ),
            "data_origin": "synthetic"
        }


if __name__ == "__main__":
    print("PROCUREMENT GENERATION TEST")
    print("-" * 60)

    records = list(generate_procurement_records(count=5))

    for record in records:
        print(record)

    print(f"\nPurchase orders generated: {len(records)}")
    print("Procurement generation test completed.")
