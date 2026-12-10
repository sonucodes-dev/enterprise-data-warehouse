from pathlib import Path
import json

import pandas as pd
from sqlalchemy import text

from src.utils.database import get_engine

ROOT = Path(__file__).resolve().parents[2]

POWERBI = ROOT / "reports/powerbi"
SEMANTIC = POWERBI / "semantic_model"
DATA = SEMANTIC / "data"
DAX = SEMANTIC / "dax"
QUERIES = SEMANTIC / "power_query"

for directory in [DATA, DAX, QUERIES]:
    directory.mkdir(parents=True, exist_ok=True)

tables = {
    "dim_date": "date_key",
    "dim_product": "product_key",
    "dim_customer": "customer_key",
    "dim_country": "country_key",
    "dim_warehouse": "warehouse_key",
    "dim_supplier": "supplier_key",
    "dim_carrier": "carrier_key",
    "dim_finance_account": "finance_account_key",
    "fact_retail_sales": "sales_key",
    "fact_inventory_movements": "inventory_key",
    "fact_shipments": "shipment_key",
    "fact_finance": "finance_key",
    "fact_procurement": "procurement_key",
    "fact_opening_inventory": "opening_inventory_key"
}

relationships = []

def relationship(fact, foreign_key, dimension,
                 primary_key, active=True):

    relationships.append({
        "from_table": fact,
        "from_column": foreign_key,
        "to_table": dimension,
        "to_column": primary_key,
        "cardinality": "many_to_one",
        "cross_filter": "single",
        "active": active
    })

for fact, keys in {
    "fact_retail_sales": [
        ("date_key", "dim_date", "date_key"),
        ("product_key", "dim_product", "product_key"),
        ("customer_key", "dim_customer", "customer_key"),
        ("country_key", "dim_country", "country_key")
    ],
    "fact_inventory_movements": [
        ("date_key", "dim_date", "date_key"),
        ("product_key", "dim_product", "product_key"),
        ("warehouse_key", "dim_warehouse", "warehouse_key")
    ],
    "fact_shipments": [
        ("delivered_date_key", "dim_date", "date_key"),
        ("customer_key", "dim_customer", "customer_key"),
        ("warehouse_key", "dim_warehouse", "warehouse_key"),
        ("carrier_key", "dim_carrier", "carrier_key"),
        ("country_key", "dim_country", "country_key")
    ],
    "fact_finance": [
        ("date_key", "dim_date", "date_key"),
        ("finance_account_key", "dim_finance_account", "finance_account_key"),
        ("warehouse_key", "dim_warehouse", "warehouse_key")
    ],
    "fact_procurement": [
        ("order_date_key", "dim_date", "date_key"),
        ("product_key", "dim_product", "product_key"),
        ("supplier_key", "dim_supplier", "supplier_key"),
        ("warehouse_key", "dim_warehouse", "warehouse_key")
    ],
    "fact_opening_inventory": [
        ("date_key", "dim_date", "date_key"),
        ("product_key", "dim_product", "product_key"),
        ("warehouse_key", "dim_warehouse", "warehouse_key")
    ]
}.items():

    for foreign_key, dimension, primary_key in keys:
        relationship(
            fact, foreign_key, dimension, primary_key
        )

relationship(
    "fact_shipments",
    "created_date_key",
    "dim_date",
    "date_key",
    False
)

relationship(
    "fact_procurement",
    "expected_date_key",
    "dim_date",
    "date_key",
    False
)

relationship(
    "fact_procurement",
    "actual_date_key",
    "dim_date",
    "date_key",
    False
)

measures = {

"Sales": {

"Gross Sales":
    """CALCULATE(SUM(fact_retail_sales[line_amount]), fact_retail_sales[transaction_type] = "SALE")""",

"Merchandise Cancellations":
    """CALCULATE(SUM(fact_retail_sales[line_amount]), fact_retail_sales[transaction_type] = "CANCELLATION", fact_retail_sales[product_type] = "MERCHANDISE")""",

"Net Merchandise Sales":
    "[Gross Sales] + [Merchandise Cancellations]",

"Net Transaction Value":
    "SUM(fact_retail_sales[line_amount])",

"Sales Orders":
    """CALCULATE(DISTINCTCOUNT(fact_retail_sales[invoice_no]), fact_retail_sales[transaction_type] = "SALE")""",

"Known Customers":
    """CALCULATE(DISTINCTCOUNT(fact_retail_sales[customer_key]), fact_retail_sales[customer_key] <> 0, fact_retail_sales[transaction_type] = "SALE")""",

"Units Sold":
    """CALCULATE(SUM(fact_retail_sales[quantity]), fact_retail_sales[transaction_type] = "SALE")""",

"Average Order Value":
    "DIVIDE([Gross Sales], [Sales Orders])",

"Cancellation Value Rate":
    "DIVIDE(ABS([Merchandise Cancellations]), [Gross Sales])",

"Previous Month Sales":
    "CALCULATE([Gross Sales], DATEADD(dim_date[full_date], -1, MONTH))",

"Monthly Sales Growth":
    "DIVIDE([Gross Sales] - [Previous Month Sales], [Previous Month Sales])"
},

"Inventory": {

"Opening Units":
    "SUM(fact_opening_inventory[opening_quantity])",

"Inventory Net Movement":
    "SUM(fact_inventory_movements[quantity_change])",

"Closing Units Full Period":
    """CALCULATE([Opening Units] + [Inventory Net Movement], REMOVEFILTERS(dim_date))""",

"Warehouse Capacity":
    "SUM(dim_warehouse[capacity])",

"Capacity Utilization":
    "DIVIDE([Closing Units Full Period], [Warehouse Capacity])",

"Inventory Movements":
    "COUNTROWS(fact_inventory_movements)",

"Inventory Damage Value":
    """CALCULATE(SUMX(fact_inventory_movements, ABS(fact_inventory_movements[quantity_change]) * fact_inventory_movements[unit_cost]), fact_inventory_movements[movement_type] = "DAMAGE")"""
},

"Logistics": {

"Completed Shipments":
    "COUNTROWS(fact_shipments)",

"On Time Shipments":
    "CALCULATE([Completed Shipments], fact_shipments[is_on_time] = TRUE())",

"Late Shipments":
    "[Completed Shipments] - [On Time Shipments]",

"On Time Delivery Rate":
    "DIVIDE([On Time Shipments], [Completed Shipments])",

"Total Shipping Cost":
    "SUM(fact_shipments[shipping_cost_gbp])",

"Average Shipping Cost":
    "DIVIDE([Total Shipping Cost], [Completed Shipments])",

"Average Delivery Hours":
    "AVERAGE(fact_shipments[delivery_duration_hours])",

"Shipped Units":
    "SUM(fact_shipments[total_units])"
},

"Finance": {

"Simulated Expenses":
    """CALCULATE(SUM(fact_finance[amount]), dim_finance_account[account_type] = "EXPENSE")""",

"Simulated Other Income":
    """CALCULATE(SUM(fact_finance[amount]), dim_finance_account[account_type] = "INCOME")""",

"Net Ledger Amount":
    "SUM(fact_finance[signed_amount])",

"Financial Transactions":
    "COUNTROWS(fact_finance)",

"Average Expense":
    """CALCULATE(AVERAGE(fact_finance[amount]), dim_finance_account[account_type] = "EXPENSE")"""
},

"Procurement": {

"Purchase Orders":
    "COUNTROWS(fact_procurement)",

"Ordered Value":
    "SUM(fact_procurement[ordered_value])",

"Accepted Value":
    "SUM(fact_procurement[accepted_value])",

"Outstanding Value":
    "SUM(fact_procurement[outstanding_value])",

"Ordered Quantity":
    "SUM(fact_procurement[ordered_quantity])",

"Active Ordered Quantity":
    """CALCULATE([Ordered Quantity], fact_procurement[order_status] <> "CANCELLED")""",

"Received Quantity":
    "SUM(fact_procurement[received_quantity])",

"Fulfillment Rate":
    "DIVIDE([Received Quantity], [Active Ordered Quantity])",

"Supplier Rejection Rate":
    "DIVIDE(SUM(fact_procurement[rejected_quantity]), [Received Quantity])"
}
}

engine = get_engine()

metadata = []

print("NEXUSDW POWER BI SEMANTIC MODEL PREPARATION")
print("=" * 80)

try:
    with engine.connect() as connection:

        connection.execute(text(
            "SET TRANSACTION ISOLATION LEVEL "
            "REPEATABLE READ READ ONLY"
        ))

        for table, key in tables.items():

            frame = pd.read_sql_query(
                text(
                    f"SELECT * FROM gold.{table} "
                    f"ORDER BY {key}"
                ),
                connection,
                coerce_float=False
            )

            if table == "fact_opening_inventory":
                frame = frame.drop(
                    columns=["source_raw_ids"],
                    errors="ignore"
                )

            if frame[key].isna().any():
                raise ValueError(f"Null primary key: {table}")

            if not frame[key].is_unique:
                raise ValueError(f"Duplicate primary key: {table}")

            path = DATA / f"{table}.csv"

            frame.to_csv(
                path,
                index=False,
                encoding="utf-8"
            )

            metadata.append({
                "table": table,
                "primary_key": key,
                "records": len(frame),
                "columns": frame.columns.tolist(),
                "size_bytes": path.stat().st_size
            })

            print(
                f"{table:<32} "
                f"{len(frame):>10,} rows | PASSED"
            )

finally:
    engine.dispose()

measure_count = 0

for domain, domain_measures in measures.items():

    lines = [
        f"// NexusDW {domain} measures",
        "// Create each measure individually in Power BI",
        ""
    ]

    for name, formula in domain_measures.items():

        lines.append(f"{name} =")
        lines.append(formula)
        lines.append("")
        measure_count += 1

    (DAX / f"{domain.lower()}_measures.dax").write_text(
        "\n".join(lines),
        encoding="utf-8"
    )

data_path = DATA.as_posix()

(QUERIES / "folder_parameter.m").write_text(
    '"' + data_path + '"',
    encoding="utf-8"
)

for table in tables:

    m = f'''let
    Source = Csv.Document(
        File.Contents(DataFolder & "/{table}.csv"),
        [
            Delimiter = ",",
            Encoding = 65001,
            QuoteStyle = QuoteStyle.Csv
        ]
    ),
    Headers = Table.PromoteHeaders(
        Source,
        [PromoteAllScalars = true]
    )
in
    Headers
'''

    (QUERIES / f"{table}.m").write_text(
        m,
        encoding="utf-8"
    )

manifest = {
    "project": "NexusDW",
    "model_type": "Fact constellation",
    "storage_mode": "Import",
    "dimension_count": 8,
    "fact_count": 6,
    "measure_count": measure_count,
    "relationship_count": len(relationships),
    "currency": "GBP",
    "tables": metadata,
    "relationships": relationships,
    "notes": [
        "Historical retail data is real.",
        "Operational datasets are synthetic.",
        "Finance is not a complete accounting ledger.",
        "Inventory closing measures represent the full period.",
        "Disable automatic relationship detection.",
        "Configure explicit data types before creating measures.",
        "Mark dim_date as the date table using full_date."
    ]
}

(SEMANTIC / "semantic_model_manifest.json").write_text(
    json.dumps(manifest, indent=2),
    encoding="utf-8"
)

(SEMANTIC / "relationships.json").write_text(
    json.dumps(relationships, indent=2),
    encoding="utf-8"
)

print("=" * 80)
print(f"Dimension tables: 8")
print(f"Fact tables: 6")
print(f"Total exported tables: {len(metadata)}")
print(f"Total exported rows: {sum(t['records'] for t in metadata):,}")
print(f"Relationship definitions: {len(relationships)}")
print(f"DAX measures generated: {measure_count}")
print(f"Power Query table templates: {len(tables)}")
print("Semantic model preparation completed.")
