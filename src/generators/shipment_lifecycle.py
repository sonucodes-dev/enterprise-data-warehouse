from datetime import timedelta

from src.utils.synthetic_helpers import create_random_generator
from src.utils.shipment_rules import load_shipment_rules


def generate_shipment_timeline(order_date, destination_country, rng, rules):
    processing = rules["processing"]
    delivery = rules["delivery"]

    created = order_date

    picked = created + timedelta(
        hours=rng.randint(
            processing["picking_hours_min"],
            processing["picking_hours_max"]
        )
    )

    dispatched = picked + timedelta(
        hours=rng.randint(
            processing["dispatch_hours_min"],
            processing["dispatch_hours_max"]
        )
    )

    domestic = destination_country == "United Kingdom"

    if domestic:
        delivery_days = rng.randint(
            delivery["domestic_days_min"],
            delivery["domestic_days_max"]
        )
    else:
        delivery_days = rng.randint(
            delivery["international_days_min"],
            delivery["international_days_max"]
        )

    delivered = dispatched + timedelta(days=delivery_days)
    in_transit = dispatched + (delivered - dispatched) / 2

    return [
        ("CREATED", created),
        ("PICKED", picked),
        ("DISPATCHED", dispatched),
        ("IN_TRANSIT", in_transit),
        ("DELIVERED", delivered)
    ]


if __name__ == "__main__":
    from datetime import datetime

    rules = load_shipment_rules()
    rng = create_random_generator(offset=600)

    for country in ["United Kingdom", "Germany"]:
        print(f"\nDestination: {country}")
        print("-" * 50)

        timeline = generate_shipment_timeline(
            datetime(2010, 6, 15, 9, 0),
            country,
            rng,
            rules
        )

        for event, timestamp in timeline:
            print(f"{event:<15} | {timestamp}")

    print("\nShipment lifecycle generation completed.")
