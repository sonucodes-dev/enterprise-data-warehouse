import math
from src.utils.synthetic_helpers import create_random_generator
from src.utils.shipment_rules import load_shipment_rules


def generate_package_details(total_units, destination_country, rng, rules):
    package = rules["package"]
    shipping = rules["shipping_cost"]

    weight_per_unit = rng.uniform(0.05, 0.50)
    total_weight = total_units * weight_per_unit

    package_count = max(
        1,
        math.ceil(total_weight / package["weight_kg_max"])
    )

    package_weight = round(
        max(package["weight_kg_min"], total_weight / package_count),
        2
    )

    shipment_weight = round(package_weight * package_count, 2)

    shipping_cost = (
        shipping["base_cost_gbp"] * package_count
        + shipment_weight * shipping["cost_per_kg_gbp"]
    )

    if destination_country != "United Kingdom":
        shipping_cost *= shipping["international_multiplier"]

    return {
        "total_units": total_units,
        "package_count": package_count,
        "weight_per_package_kg": package_weight,
        "total_weight_kg": shipment_weight,
        "shipping_cost_gbp": round(shipping_cost, 2)
    }


if __name__ == "__main__":
    rng = create_random_generator(offset=700)
    rules = load_shipment_rules()

    print("SHIPMENT PACKAGE SIMULATION")
    print("-" * 50)

    for units, country in [
        (50, "United Kingdom"),
        (100, "Germany"),
        (500, "France")
    ]:
        print(f"\nDestination: {country}")
        print(generate_package_details(units, country, rng, rules))

    print("\nPackage simulation completed successfully.")

