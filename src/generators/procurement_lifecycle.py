from datetime import timedelta

from src.utils.procurement_rules import load_procurement_rules
from src.utils.synthetic_helpers import create_random_generator


def generate_procurement_timeline(order_date, supplier, status, rng, rules):
    lead_time = supplier["lead_time_days"]

    expected_date = order_date + timedelta(days=lead_time)

    actual_date = None
    delay_days = None
    is_on_time = None

    if status in ["RECEIVED", "PARTIALLY_RECEIVED"]:

        if rng.random() < supplier["reliability_score"]:
            deviation = -rng.randint(
                0, rules["delivery"]["early_days_max"]
            )
        else:
            deviation = rng.randint(
                1, rules["delivery"]["late_days_max"]
            )

        actual_date = max(
            order_date + timedelta(days=1),
            expected_date + timedelta(days=deviation)
        )

        delay_days = max(
            0, (actual_date - expected_date).days
        )

        is_on_time = actual_date <= expected_date

    return {
        "order_date": order_date.isoformat(),
        "expected_delivery_date": expected_date.isoformat(),
        "actual_delivery_date": (
            actual_date.isoformat() if actual_date else None
        ),
        "expected_lead_time_days": lead_time,
        "actual_lead_time_days": (
            (actual_date - order_date).days
            if actual_date else None
        ),
        "delay_days": delay_days,
        "is_on_time": is_on_time
    }


if __name__ == "__main__":
    from datetime import date

    rules = load_procurement_rules()
    rng = create_random_generator(offset=1200)

    supplier = {
        "lead_time_days": 15,
        "reliability_score": 0.85
    }

    print("PROCUREMENT LIFECYCLE TEST")
    print("-" * 60)

    for status in rules["purchase_order_status"]:
        print(f"\nStatus: {status}")

        print(generate_procurement_timeline(
            date(2010, 6, 15),
            supplier,
            status,
            rng,
            rules
        ))

    print("\nProcurement lifecycle test completed.")
