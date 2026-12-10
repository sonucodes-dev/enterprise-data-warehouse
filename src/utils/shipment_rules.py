from pathlib import Path
import yaml

from src.utils.synthetic_config import load_synthetic_config

ROOT = Path(__file__).resolve().parents[2]


def load_shipment_rules():
    path = ROOT / "config" / "shipment_rules.yml"

    with path.open("r", encoding="utf-8-sig") as file:
        rules = yaml.safe_load(file)["shipment_rules"]

    events = rules["event_sequence"]
    event_count = rules["events_per_shipment"]

    expected_sequence = [
        "CREATED",
        "PICKED",
        "DISPATCHED",
        "IN_TRANSIT",
        "DELIVERED"
    ]

    if events != expected_sequence or event_count != len(events):
        raise ValueError("Invalid shipment event sequence.")

    for section, minimum, maximum in [
        ("processing", "picking_hours_min", "picking_hours_max"),
        ("processing", "dispatch_hours_min", "dispatch_hours_max"),
        ("delivery", "domestic_days_min", "domestic_days_max"),
        ("delivery", "international_days_min", "international_days_max"),
        ("package", "weight_kg_min", "weight_kg_max")
    ]:
        if not 0 < rules[section][minimum] <= rules[section][maximum]:
            raise ValueError(f"Invalid range: {minimum}")

    if any(value <= 0 for value in rules["shipping_cost"].values()):
        raise ValueError("Invalid shipping cost settings.")

    config = load_synthetic_config()
    total_events = config["datasets"]["shipments"]["records"]

    if total_events % event_count != 0:
        raise ValueError("Event count must be divisible by events per shipment.")

    return rules


if __name__ == "__main__":
    rules = load_shipment_rules()
    config = load_synthetic_config()

    total_events = config["datasets"]["shipments"]["records"]
    shipment_count = total_events // rules["events_per_shipment"]

    print("Shipment configuration loaded successfully.")
    print(f"Events per shipment: {rules['events_per_shipment']}")
    print(f"Total shipments: {shipment_count:,}")
    print(f"Total shipment events: {total_events:,}")
    print("Configuration validation: PASSED")
