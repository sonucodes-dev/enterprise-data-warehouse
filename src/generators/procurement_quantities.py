from src.utils.procurement_rules import load_procurement_rules
from src.utils.synthetic_helpers import create_random_generator


def generate_procurement_quantities(status, rng, rules):
    ordered = rng.randint(
        rules["quantity"]["minimum"],
        rules["quantity"]["maximum"]
    )

    if status == "RECEIVED":
        received = ordered
    elif status == "PARTIALLY_RECEIVED":
        received = rng.randint(1, ordered - 1)
    else:
        received = 0

    rejected = 0

    if received > 0:
        if rng.random() < rules["quality"]["rejection_probability"]:
            maximum = int(
                received * rules["quality"]["maximum_rejection_rate"]
            )

            if maximum > 0:
                rejected = rng.randint(1, maximum)

    accepted = received - rejected

    outstanding = (
        0 if status == "CANCELLED"
        else ordered - received
    )

    return {
        "ordered_quantity": ordered,
        "received_quantity": received,
        "rejected_quantity": rejected,
        "accepted_quantity": accepted,
        "outstanding_quantity": outstanding,
        "rejection_rate": round(
            rejected / received, 4
        ) if received else None,
        "fulfillment_rate": round(received / ordered, 4)
    }


if __name__ == "__main__":
    rules = load_procurement_rules()
    rng = create_random_generator(offset=1300)

    print("PROCUREMENT QUANTITY AND QUALITY TEST")
    print("-" * 60)

    for status in rules["purchase_order_status"]:
        print(f"\nStatus: {status}")
        print(generate_procurement_quantities(status, rng, rules))

    print("\nProcurement quantity generation completed.")
