from decimal import Decimal

from src.utils.procurement_rules import load_procurement_rules
from src.utils.synthetic_helpers import create_random_generator


def calculate_procurement_costs(quantities, rng, rules):
    minimum = Decimal(str(rules["unit_cost"]["minimum"]))
    maximum = Decimal(str(rules["unit_cost"]["maximum"]))

    unit_cost = Decimal(
        rng.randint(
            int(minimum * 100),
            int(maximum * 100)
        )
    ) / Decimal("100")

    unit_cost = unit_cost.quantize(Decimal("0.01"))

    ordered_value = quantities["ordered_quantity"] * unit_cost
    received_value = quantities["received_quantity"] * unit_cost
    rejected_value = quantities["rejected_quantity"] * unit_cost
    accepted_value = quantities["accepted_quantity"] * unit_cost
    outstanding_value = quantities["outstanding_quantity"] * unit_cost

    return {
        "unit_cost": unit_cost,
        "ordered_value": ordered_value,
        "received_value": received_value,
        "rejected_value": rejected_value,
        "accepted_value": accepted_value,
        "outstanding_value": outstanding_value,
        "currency": rules["currency"]
    }


if __name__ == "__main__":
    rules = load_procurement_rules()
    rng = create_random_generator(offset=1400)

    quantities = {
        "ordered_quantity": 100,
        "received_quantity": 80,
        "rejected_quantity": 5,
        "accepted_quantity": 75,
        "outstanding_quantity": 20
    }

    costs = calculate_procurement_costs(quantities, rng, rules)

    print("PROCUREMENT FINANCIAL CALCULATION")
    print("-" * 55)

    for name, value in costs.items():
        print(f"{name:<25}: {value}")

    assert costs["received_value"] == (
        costs["accepted_value"] + costs["rejected_value"]
    )

    print("\nProcurement financial calculation: PASSED")
