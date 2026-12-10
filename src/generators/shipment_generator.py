from src.utils.synthetic_config import load_synthetic_config
from src.utils.synthetic_helpers import create_random_generator
from src.utils.shipment_rules import load_shipment_rules
from src.utils.shipment_selection import select_shipment_orders
from src.generators.warehouse_master import get_warehouses
from src.generators.carrier_master import get_carriers
from src.generators.shipment_lifecycle import generate_shipment_timeline
from src.generators.shipment_package import generate_package_details
from src.generators.shipment_sla import calculate_delivery_sla


def generate_shipment_events(count=None):
    config = load_synthetic_config()
    rules = load_shipment_rules()
    rng = create_random_generator(offset=800)

    orders = select_shipment_orders()
    warehouses = get_warehouses()
    carriers = get_carriers()

    if count is not None:
        orders = orders[:count]

    event_id = 0

    for i, order in enumerate(orders, start=1):
        shipment_id = f"SHP{i:08d}"

        warehouse = rng.choice(warehouses)
        carrier = rng.choice(carriers)

        country = order["destination_country"]

        timeline = generate_shipment_timeline(
            order["order_date"],
            country,
            rng,
            rules
        )

        package = generate_package_details(
            order["total_units"],
            country,
            rng,
            rules
        )

        sla = calculate_delivery_sla(
            timeline[0][1],
            timeline[-1][1],
            country
        )

        for sequence, (event, timestamp) in enumerate(timeline, start=1):
            event_id += 1

            yield {
                "event_id": f"EVT{event_id:09d}",
                "shipment_id": shipment_id,
                "invoice_no": order["invoice_no"],
                "customer_id": order["customer_id"],
                "warehouse_id": warehouse["warehouse_id"],
                "carrier_id": carrier["carrier_id"],
                "destination_country": country,
                "event_sequence": sequence,
                "event_type": event,
                "event_timestamp": timestamp.isoformat(sep=" "),
                **package,
                **sla,
                "currency": config["simulation"]["currency"],
                "data_origin": "synthetic"
            }


if __name__ == "__main__":
    print("SHIPMENT EVENT GENERATION TEST")
    print("-" * 60)

    records = list(generate_shipment_events(count=2))

    for record in records:
        print(record)

    print(f"\nShipments: {len(set(r['shipment_id'] for r in records))}")
    print(f"Events generated: {len(records)}")
