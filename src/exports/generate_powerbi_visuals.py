from pathlib import Path
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parents[2]

PROJECT = ROOT / "reports/powerbi/NexusDW"
REPORT = PROJECT / "NexusDW.Report/definition"
MODEL = PROJECT / "NexusDW.SemanticModel/definition"
PAGES = REPORT / "pages"

SCHEMA = (
    "https://developer.microsoft.com/json-schemas/fabric"
    "/item/report/definition/visualContainer/2.7.0/schema.json"
)

def write_json(path, data):

    path.parent.mkdir(parents=True, exist_ok=True)

    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

class VisualBuilder:

    def __init__(self, page_name):

        self.page_name = page_name

        self.page_id = hashlib.sha1(
            page_name.encode("utf-8")
        ).hexdigest()[:20]

        self.directory = PAGES / self.page_id / "visuals"
        self.directory.mkdir(parents=True, exist_ok=True)

        self.count = 0

        if not (PAGES / self.page_id / "page.json").exists():
            raise ValueError(f"Unknown page: {page_name}")

    @staticmethod
    def field(table, name, kind="Column"):

        return {
            "field": {
                kind: {
                    "Expression": {
                        "SourceRef": {
                            "Entity": table
                        }
                    },
                    "Property": name
                }
            },
            "queryRef": f"{table}.{name}",
            "nativeQueryRef": name,
            "active": True
        }

    @staticmethod
    def literal(value):

        if isinstance(value, bool):
            value = str(value).lower()

        elif isinstance(value, str):
            value = "'" + value.replace("'", "''") + "'"

        else:
            value = str(value) + "D"

        return {
            "expr": {
                "Literal": {
                    "Value": value
                }
            }
        }

    def create(
        self,
        title,
        visual_type,
        x,
        y,
        width,
        height,
        roles
    ):

        if min(x, y) < 0 or min(width, height) <= 0:
            raise ValueError(f"Invalid visual position: {title}")

        if x + width > 1600 or y + height > 900:
            raise ValueError(f"Visual exceeds canvas: {title}")

        visual_id = hashlib.sha1(
            f"{self.page_name}:{title}".encode("utf-8")
        ).hexdigest()[:20]

        self.count += 1

        definition = {
            "$schema": SCHEMA,
            "name": visual_id,
            "position": {
                "x": x,
                "y": y,
                "z": self.count * 1000,
                "height": height,
                "width": width,
                "tabOrder": self.count * 1000
            },
            "visual": {
                "visualType": visual_type,
                "query": {
                    "queryState": {
                        role: {
                            "projections": fields
                        }
                        for role, fields in roles.items()
                    }
                },
                "visualContainerObjects": {
                    "title": [{
                        "properties": {
                            "show": self.literal(True),
                            "text": self.literal(title)
                        }
                    }]
                },
                "drillFilterOtherVisuals": True
            }
        }

        path = self.directory / visual_id / "visual.json"

        write_json(path, definition)

        return definition

    def card(self, title, table, measure, x, y, w, h):

        return self.create(
            title, "cardVisual", x, y, w, h,
            {
                "Data": [
                    self.field(table, measure, "Measure")
                ]
            }
        )

    def chart(
        self, title, chart_type,
        category_table, category_column,
        measure_table, measure_names,
        x, y, w, h
    ):

        return self.create(
            title, chart_type, x, y, w, h,
            {
                "Category": [
                    self.field(category_table, category_column)
                ],
                "Y": [
                    self.field(measure_table, measure, "Measure")
                    for measure in measure_names
                ]
            }
        )

    def slicer(self, title, table, column, x, y, w, h):

        return self.create(
            title, "slicer", x, y, w, h,
            {
                "Values": [
                    self.field(table, column)
                ]
            }
        )

    def table(self, title, fields, x, y, w, h):

        return self.create(
            title, "tableEx", x, y, w, h,
            {
                "Values": [
                    self.field(table, name, kind)
                    for table, name, kind in fields
                ]
            }
        )

def build_model_index():

    index = {}

    for path in sorted((MODEL / "tables").glob("*.tmdl")):

        content = path.read_text(encoding="utf-8")

        columns = set(
            re.findall(
                r"(?m)^\tcolumn ([^\n]+)$",
                content
            )
        )

        measures = set(
            re.findall(
                r"(?m)^\tmeasure '([^']+)' =",
                content
            )
        )

        index[path.stem] = {
            "Column": columns,
            "Measure": measures
        }

    return index

def validate_fields(definition, model_index):

    visual = definition["visual"]

    roles = visual["query"]["queryState"]

    count = 0

    for role in roles.values():

        for projection in role["projections"]:

            for kind, field in projection["field"].items():

                table = field["Expression"]["SourceRef"]["Entity"]
                name = field["Property"]

                if table not in model_index:
                    raise ValueError(f"Unknown table: {table}")

                if name not in model_index[table][kind]:
                    raise ValueError(
                        f"Unknown {kind}: {table}.{name}"
                    )

                count += 1

    return count

def main():

    print("NEXUSDW PBIR VISUAL GENERATOR")
    print("=" * 75)

    model_index = build_model_index()

    assert len(model_index) == 14

    overview = VisualBuilder("Executive Overview")

    sales = "fact_retail_sales"
    inventory = "fact_inventory_movements"
    logistics = "fact_shipments"
    finance = "fact_finance"
    procurement = "fact_procurement"

    visuals = []

    cards = [
        ("Historical Gross Sales", sales, "Gross Sales"),
        ("Historical Sales Orders", sales, "Sales Orders"),
        ("Simulated Closing Units", inventory, "Closing Units Full Period"),
        ("Simulated Shipments", logistics, "Completed Shipments"),
        ("Simulated On-Time Rate", logistics, "On Time Delivery Rate"),
        ("Simulated Purchase Orders", procurement, "Purchase Orders")
    ]

    for i, (title, table, measure) in enumerate(cards):

        visuals.append(
            overview.card(
                title, table, measure,
                20 + i * 260, 20, 250, 140
            )
        )

    visuals.append(
        overview.chart(
            "Historical Monthly Merchandise Sales",
            "lineChart",
            "dim_date", "year_month",
            sales, ["Gross Sales", "Net Merchandise Sales"],
            20, 180, 1010, 340
        )
    )

    visuals.append(
        overview.chart(
            "Simulated Delivery Performance",
            "donutChart",
            logistics, "sla_status",
            logistics, ["Completed Shipments"],
            1050, 180, 530, 340
        )
    )

    visuals.append(
        overview.chart(
            "Simulated Warehouse Closing Stock",
            "clusteredBarChart",
            "dim_warehouse", "warehouse_id",
            inventory, ["Closing Units Full Period"],
            20, 540, 760, 340
        )
    )

    visuals.append(
        overview.chart(
            "Simulated Procurement by Status",
            "clusteredColumnChart",
            procurement, "order_status",
            procurement, ["Purchase Orders"],
            800, 540, 780, 340
        )
    )

    bindings = 0

    for definition in visuals:

        bindings += validate_fields(
            definition, model_index
        )

        print(
            f"{definition['visual']['visualType']:<24}"
            f" | Field bindings PASSED"
        )

    summary = {
        "page": "Executive Overview",
        "visuals_generated": len(visuals),
        "kpi_cards": 6,
        "charts": 4,
        "field_bindings_validated": bindings,
        "canvas_width": 1600,
        "canvas_height": 900,
        "status": "PASSED",
        "desktop_rendering_verified": False
    }

    write_json(
        ROOT / "reports/powerbi/visual_generation_summary.json",
        summary
    )

    print("=" * 75)
    print(f"Model tables indexed: {len(model_index)}")
    print(f"Visual definitions generated: {len(visuals)}")
    print(f"KPI cards: 6")
    print(f"Charts: 4")
    print(f"Field bindings validated: {bindings}")
    print("Visual generator validation: PASSED")
    print("Executive Overview generation completed.")

if __name__ == "__main__":
    main()
