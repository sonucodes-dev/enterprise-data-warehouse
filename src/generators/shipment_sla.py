from datetime import timedelta

from src.utils.synthetic_helpers import create_random_generator


def calculate_delivery_sla(created, delivered, destination_country):
    domestic = destination_country == "United Kingdom"

    promised_days = 4 if domestic else 14

    promised_delivery = created + timedelta(days=promised_days)

    delivery_hours = (
        delivered - created
    ).total_seconds() / 3600

    delay_hours = max(
        0,
        (delivered - promised_delivery).total_seconds() / 3600
    )

    return {
        "promised_delivery_at": promised_delivery.isoformat(sep=" "),
        "delivery_duration_hours": round(delivery_hours, 2),
        "delay_hours": round(delay_hours, 2),
        "is_on_time": delivered <= promised_delivery,
        "sla_status": (
            "ON_TIME" if delivered <= promised_delivery else "LATE"
        )
    }


if __name__ == "__main__":
    from datetime import datetime

    created = datetime(2010, 6, 15, 9, 0)

    print("SHIPMENT SLA SIMULATION")
    print("-" * 50)

    for country, days in [
        ("United Kingdom", 3),
        ("United Kingdom", 6),
        ("Germany", 12),
        ("Germany", 18)
    ]:
        delivered = created + timedelta(days=days)

        print(f"\nDestination: {country}")
        print(f"Actual delivery days: {days}")
        print(calculate_delivery_sla(created, delivered, country))

    print("\nSLA simulation completed successfully.")
