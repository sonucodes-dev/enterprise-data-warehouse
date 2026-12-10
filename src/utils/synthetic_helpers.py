import random
from datetime import date, timedelta

from src.utils.synthetic_config import load_synthetic_config


def create_random_generator(offset=0):
    config = load_synthetic_config()
    seed = config["simulation"]["seed"]
    return random.Random(seed + offset)


def get_date_range():
    config = load_synthetic_config()["simulation"]

    return (
        date.fromisoformat(config["date_start"]),
        date.fromisoformat(config["date_end"])
    )


def random_date(rng, start, end):
    days = (end - start).days
    return start + timedelta(days=rng.randint(0, days))


if __name__ == "__main__":
    rng = create_random_generator()
    start, end = get_date_range()

    print("Synthetic utilities initialized successfully.")
    print(f"Date range: {start} to {end}")
    print("Sample generated dates:")

    for _ in range(5):
        print(random_date(rng, start, end))
