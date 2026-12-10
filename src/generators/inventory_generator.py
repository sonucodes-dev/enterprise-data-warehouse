from collections import defaultdict
from src.utils.adaptive_inventory import get_adaptive_weights
from datetime import timedelta

from src.utils.synthetic_config import load_synthetic_config
from src.utils.synthetic_helpers import create_random_generator, get_date_range
from src.utils.inventory_rules import load_inventory_rules
from src.generators.warehouse_master import get_warehouses
from src.generators.opening_inventory import generate_opening_inventory


def generate_inventory_records(count=None):
    config = load_synthetic_config()
    rules = load_inventory_rules()

    if count is None:
        count = config["datasets"]["inventory"]["records"]

    rng = create_random_generator(offset=300)
    start, end = get_date_range()

    warehouses = get_warehouses()
    opening = generate_opening_inventory()

    balances = {}
    warehouse_totals = defaultdict(int)
    warehouse_products = defaultdict(list)

    capacities = {
        w["warehouse_id"]: w["capacity"]
        for w in warehouses
    }

    for record in opening:
        wid = record["warehouse_id"]
        product = record["stock_code"]
        quantity = record["opening_quantity"]

        balances[(wid, product)] = quantity
        warehouse_totals[wid] += quantity
        warehouse_products[wid].append(product)

    products = sorted({r["stock_code"] for r in opening})

    product_costs = {
        product: round(rng.uniform(
            rules["unit_cost"]["minimum"],
            rules["unit_cost"]["maximum"]
        ), 2)
        for product in products
    }

    movement_types = list(rules["movement_weights"])
    capacity_settings = rules["capacity_management"]

    max_quantity = rules["max_movement_quantity"]

    day_range = (end - start).days + 1

    for i in range(1, count + 1):

        while True:
            wid = rng.choice(warehouses)["warehouse_id"]
            product = rng.choice(warehouse_products[wid])

            current_stock = balances[(wid, product)]
            free_capacity = capacities[wid] - warehouse_totals[wid]

            utilization = warehouse_totals[wid] / capacities[wid]

            adaptive_weights = get_adaptive_weights(
                rules["movement_weights"],
                utilization,
                capacity_settings
            )

            weights = [adaptive_weights[m] for m in movement_types]

            movement = rng.choices(
                movement_types,
                weights=weights,
                k=1
            )[0]

            if movement == "ADJUSTMENT":
                direction = rng.choice([-1, 1])
            elif movement in ["SALE", "DAMAGE"]:
                direction = -1
            else:
                direction = 1

            available = (
                free_capacity if direction > 0
                else current_stock
            )

            limit = min(max_quantity, available)

            if limit > 0:
                quantity = rng.randint(1, limit) * direction
                break

        balances[(wid, product)] += quantity
        warehouse_totals[wid] += quantity

        movement_date = start + timedelta(
            days=((i - 1) * day_range) // count
        )

        yield {
            "movement_id": f"INV{i:09d}",
            "stock_code": product,
            "warehouse_id": wid,
            "movement_date": movement_date.isoformat(),
            "movement_type": movement,
            "quantity_change": quantity,
            "unit_cost": product_costs[product],
            "currency": config["simulation"]["currency"],
            "data_origin": "synthetic"
        }


if __name__ == "__main__":
    print("Capacity-aware inventory generator initialized.")

    for record in generate_inventory_records(count=5):
        print(record)

