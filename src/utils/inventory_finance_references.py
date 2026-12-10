import pandas as pd

from src.utils.synthetic_config import load_synthetic_config


def load_inventory_losses():
    config = load_synthetic_config()

    df = pd.read_csv(
        config["datasets"]["inventory"]["output"],
        dtype={"stock_code": str}
    )

    losses = df[df["movement_type"] == "DAMAGE"].copy()

    losses["loss_amount_gbp"] = (
        losses["quantity_change"].abs() * losses["unit_cost"]
    ).round(2)

    columns = [
        "movement_id",
        "stock_code",
        "warehouse_id",
        "movement_date",
        "quantity_change",
        "unit_cost",
        "loss_amount_gbp"
    ]

    if losses["movement_id"].duplicated().any():
        raise ValueError("Duplicate inventory loss references.")

    return losses[columns].sort_values(
        "movement_id"
    ).to_dict("records")


if __name__ == "__main__":
    losses = load_inventory_losses()

    print("INVENTORY LOSS FINANCIAL REFERENCES")
    print("-" * 55)

    print(f"Damage movements: {len(losses):,}")

    total_units = sum(abs(r["quantity_change"]) for r in losses)
    total_loss = sum(r["loss_amount_gbp"] for r in losses)

    print(f"Total damaged units: {total_units:,}")
    print(f"Total inventory losses: GBP {total_loss:,.2f}")

    print("\nSample inventory loss references:")

    for record in losses[:3]:
        print(record)
