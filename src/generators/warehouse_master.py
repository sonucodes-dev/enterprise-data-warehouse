WAREHOUSES = [
    {"warehouse_id": "WH001", "city": "London", "region": "South East", "capacity": 100000},
    {"warehouse_id": "WH002", "city": "Manchester", "region": "North West", "capacity": 75000},
    {"warehouse_id": "WH003", "city": "Birmingham", "region": "West Midlands", "capacity": 85000},
    {"warehouse_id": "WH004", "city": "Leeds", "region": "Yorkshire", "capacity": 60000},
    {"warehouse_id": "WH005", "city": "Bristol", "region": "South West", "capacity": 50000}
]


def get_warehouses():
    return [
        {
            **warehouse,
            "country": "United Kingdom",
            "data_origin": "synthetic"
        }
        for warehouse in WAREHOUSES
    ]


if __name__ == "__main__":
    warehouses = get_warehouses()

    print(f"Total warehouses: {len(warehouses)}")

    for warehouse in warehouses:
        print(
            f"{warehouse['warehouse_id']} | "
            f"{warehouse['city']} | "
            f"Capacity: {warehouse['capacity']:,}"
        )

    print(f"Total capacity: {sum(w['capacity'] for w in warehouses):,} units")
