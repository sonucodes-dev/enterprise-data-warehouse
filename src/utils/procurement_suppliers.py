from collections import defaultdict

from src.generators.product_supplier_mapping import (
    generate_product_supplier_mapping
)
from src.generators.supplier_master import get_suppliers
from src.utils.synthetic_helpers import create_random_generator


def load_supplier_catalog():
    catalog = defaultdict(list)

    suppliers = {
        s["supplier_id"]: s
        for s in get_suppliers()
    }

    for mapping in generate_product_supplier_mapping():
        supplier = suppliers[mapping["supplier_id"]]

        catalog[mapping["stock_code"]].append({
            **mapping,
            "reliability_score": supplier["reliability_score"],
            "supplier_country": supplier["country"]
        })

    return dict(catalog)


def select_supplier(stock_code, catalog, rng):
    candidates = catalog.get(stock_code)

    if not candidates:
        raise ValueError(f"No supplier found for {stock_code}")

    weights = [
        1 / supplier["supplier_rank"]
        for supplier in candidates
    ]

    return rng.choices(candidates, weights=weights, k=1)[0]


if __name__ == "__main__":
    catalog = load_supplier_catalog()
    rng = create_random_generator(offset=1100)

    print("PROCUREMENT SUPPLIER CATALOG")
    print("-" * 55)

    print(f"Products in catalog: {len(catalog):,}")
    print(f"Supplier relationships: {sum(map(len, catalog.values())):,}")

    print("\nSample supplier selections:")

    for stock_code in sorted(catalog)[:5]:
        supplier = select_supplier(stock_code, catalog, rng)

        print(
            f"{stock_code} | "
            f"{supplier['supplier_id']} | "
            f"Rank: {supplier['supplier_rank']} | "
            f"Lead time: {supplier['lead_time_days']} days | "
            f"Reliability: {supplier['reliability_score']:.0%}"
        )

    print("\nSupplier selection test completed successfully.")
