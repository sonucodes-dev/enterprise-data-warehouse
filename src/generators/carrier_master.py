from src.utils.synthetic_helpers import create_random_generator


def get_carriers():
    rng = create_random_generator(offset=200)

    carriers = []

    for i in range(1, 11):
        carriers.append({
            "carrier_id": f"CAR{i:03d}",
            "carrier_name": f"Nexus Logistics Partner {i:02d}",
            "service_type": rng.choice([
                "Standard",
                "Express",
                "Economy"
            ]),
            "transport_mode": rng.choice([
                "Road",
                "Air",
                "Sea"
            ]),
            "reliability_score": round(rng.uniform(0.80, 0.99), 2),
            "data_origin": "synthetic"
        })

    return carriers


if __name__ == "__main__":
    carriers = get_carriers()

    print(f"Total carriers: {len(carriers)}")

    for carrier in carriers:
        print(carrier)
