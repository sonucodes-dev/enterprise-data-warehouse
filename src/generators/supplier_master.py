from faker import Faker
from src.utils.synthetic_helpers import create_random_generator


def get_suppliers(count=100):
    fake = Faker("en_GB")
    fake.seed_instance(42)

    rng = create_random_generator(offset=100)

    suppliers = []

    for i in range(1, count + 1):
        suppliers.append({
            "supplier_id": f"SUP{i:04d}",
            "supplier_name": fake.company(),
            "country": rng.choice([
                "United Kingdom",
                "Germany",
                "France",
                "India",
                "China",
                "Netherlands"
            ]),
            "lead_time_days": rng.randint(3, 45),
            "reliability_score": round(rng.uniform(0.70, 0.99), 2),
            "data_origin": "synthetic"
        })

    return suppliers


if __name__ == "__main__":
    suppliers = get_suppliers()

    print(f"Total suppliers: {len(suppliers)}")
    print("Sample supplier records:")

    for supplier in suppliers[:5]:
        print(supplier)
