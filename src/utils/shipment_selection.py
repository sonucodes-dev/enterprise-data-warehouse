from datetime import datetime, time, timedelta

from src.utils.shipment_orders import load_shipment_orders
from src.utils.shipment_rules import load_shipment_rules
from src.utils.synthetic_config import load_synthetic_config
from src.utils.synthetic_helpers import (
    create_random_generator,
    get_date_range
)


def select_shipment_orders():
    config = load_synthetic_config()
    rules = load_shipment_rules()
    rng = create_random_generator(offset=500)

    target = (
        config["datasets"]["shipments"]["records"]
        // rules["events_per_shipment"]
    )

    orders = load_shipment_orders()
    _, end = get_date_range()

    max_duration = timedelta(
        hours=(
            rules["processing"]["picking_hours_max"]
            + rules["processing"]["dispatch_hours_max"]
        ),
        days=rules["delivery"]["international_days_max"]
    )

    cutoff = datetime.combine(end, time.max) - max_duration

    eligible = [
        order for order in orders
        if order["order_date"] <= cutoff
    ]

    if len(eligible) < target:
        raise ValueError("Insufficient eligible shipment orders.")

    selected = rng.sample(eligible, target)

    return sorted(
        selected,
        key=lambda order: (order["order_date"], order["invoice_no"])
    )


if __name__ == "__main__":
    orders = select_shipment_orders()

    print("SHIPMENT ORDER SELECTION")
    print("-" * 50)
    print(f"Selected orders: {len(orders):,}")
    print(f"Unique invoices: {len(set(o['invoice_no'] for o in orders)):,}")
    print(f"Earliest order: {orders[0]['order_date']}")
    print(f"Latest order: {orders[-1]['order_date']}")
    print("Order selection completed successfully.")
