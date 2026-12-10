def get_adaptive_weights(base_weights, utilization, settings):
    weights = base_weights.copy()

    if not settings["adaptive_movement_weights"]:
        return weights

    lower = settings["lower_utilization_threshold"]
    target = settings["target_utilization"]
    upper = settings["upper_utilization_threshold"]

    if not 0 <= lower < target < upper <= 1:
        raise ValueError("Invalid utilization thresholds.")

    if utilization < lower:
        inbound_factor = 2.0
        outbound_factor = 0.5

    elif utilization > upper:
        inbound_factor = 0.1
        outbound_factor = 3.0

    elif utilization < target:
        inbound_factor = 1.2
        outbound_factor = 1.0

    else:
        inbound_factor = 0.15
        outbound_factor = 3.0

    for movement in ["RECEIPT", "RETURN"]:
        weights[movement] *= inbound_factor

    for movement in ["SALE", "DAMAGE"]:
        weights[movement] *= outbound_factor

    return weights


if __name__ == "__main__":
    from src.utils.inventory_rules import load_inventory_rules

    rules = load_inventory_rules()

    print("ADAPTIVE MOVEMENT WEIGHT TEST")
    print("-" * 60)

    for utilization in [0.50, 0.65, 0.75, 0.85, 0.95]:
        weights = get_adaptive_weights(
            rules["movement_weights"],
            utilization,
            rules["capacity_management"]
        )

        print(f"\nUtilization: {utilization:.0%}")
        print(weights)

    print("\nAdaptive weighting test completed.")

