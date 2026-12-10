from pathlib import Path
from datetime import datetime
import json
import shutil

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"
PROJECT = BASE / "NexusDW"
REPORT = PROJECT / "NexusDW.Report"

DESIGN = BASE / "design_system"
DESIGN.mkdir(parents=True, exist_ok=True)

BACKUP = (
    ROOT / "data/processed/powerbi_backups"
    / ("premium_v2_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
)

shutil.copytree(PROJECT, BACKUP)

def write_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

colors = {
    "canvas": "#080D17",
    "surface": "#0D1523",
    "visual": "#111B2B",
    "elevated": "#192639",
    "border": "#26364A",
    "gridline": "#334155",

    "text_primary": "#F8FAFC",
    "text_secondary": "#B8C5D6",
    "text_muted": "#94A3B8",

    "sky": "#38BDF8",
    "teal": "#2DD4BF",
    "indigo": "#818CF8",
    "violet": "#A78BFA",
    "emerald": "#34D399",
    "amber": "#FBBF24",
    "rose": "#FB7185",
    "orange": "#FB923C",
    "blue": "#60A5FA",
    "orchid": "#C084FC",
    "cyan": "#22D3EE",
    "slate": "#64748B"
}

C = colors

pages = {
    "Executive Overview": {
        "accent": C["sky"],
        "title": "Executive Intelligence",
        "subtitle": "Unified business and operational performance",
        "origin": "Historical retail and simulated operations",
        "number": "01"
    },

    "Sales Intelligence": {
        "accent": C["indigo"],
        "title": "Sales Intelligence",
        "subtitle": "Commercial performance and customer analytics",
        "origin": "Historical retail data",
        "number": "02"
    },

    "Inventory Intelligence": {
        "accent": C["teal"],
        "title": "Inventory Intelligence",
        "subtitle": "Stock movement, warehouse capacity and inventory health",
        "origin": "Simulated operational data",
        "number": "03"
    },

    "Logistics Intelligence": {
        "accent": C["blue"],
        "title": "Logistics Intelligence",
        "subtitle": "Delivery reliability and transportation performance",
        "origin": "Simulated operational data",
        "number": "04"
    },

    "Financial Intelligence": {
        "accent": C["orange"],
        "title": "Financial Intelligence",
        "subtitle": "Operating expenses and simulated financial activity",
        "origin": "Simulated ledger - not business profit",
        "number": "05"
    },

    "Procurement Intelligence": {
        "accent": C["orchid"],
        "title": "Procurement Intelligence",
        "subtitle": "Supplier performance and purchase order fulfillment",
        "origin": "Simulated operational data",
        "number": "06"
    },

    "Data Quality and Engineering": {
        "accent": C["violet"],
        "title": "Engineering Observability",
        "subtitle": "Data reliability, validation and warehouse performance",
        "origin": "Measured local engineering results",
        "number": "07"
    }
}

measure_colors = {

    # Sales

    "Gross Sales": C["sky"],
    "Net Merchandise Sales": C["violet"],
    "Net Transaction Value": C["sky"],
    "Merchandise Cancellations": C["rose"],
    "Sales Orders": C["indigo"],
    "Known Customers": C["teal"],
    "Units Sold": C["blue"],
    "Average Order Value": C["sky"],
    "Cancellation Value Rate": C["rose"],
    "Previous Month Sales": C["slate"],
    "Monthly Sales Growth": C["sky"],

    # Inventory

    "Opening Units": C["slate"],
    "Closing Units Full Period": C["teal"],
    "Capacity Utilization": C["teal"],
    "Warehouse Capacity": C["slate"],
    "Inventory Movements": C["violet"],
    "Inventory Net Movement": C["sky"],
    "Inventory Damage Value": C["rose"],

    # Logistics

    "Completed Shipments": C["blue"],
    "On Time Shipments": C["emerald"],
    "Late Shipments": C["rose"],
    "On Time Delivery Rate": C["teal"],
    "Total Shipping Cost": C["blue"],
    "Average Shipping Cost": C["orange"],
    "Average Delivery Hours": C["amber"],
    "Shipped Units": C["indigo"],

    # Finance

    "Simulated Expenses": C["orange"],
    "Simulated Other Income": C["emerald"],
    "Net Ledger Amount": C["slate"],
    "Financial Transactions": C["indigo"],
    "Average Expense": C["orange"],

    # Procurement

    "Purchase Orders": C["orchid"],
    "Ordered Value": C["blue"],
    "Accepted Value": C["emerald"],
    "Outstanding Value": C["amber"],
    "Ordered Quantity": C["blue"],
    "Active Ordered Quantity": C["sky"],
    "Received Quantity": C["emerald"],
    "Fulfillment Rate": C["teal"],
    "Supplier Rejection Rate": C["rose"],

    # Engineering

    "Passed dbt Tests": C["emerald"],
    "Verified Export Files": C["emerald"],
    "Cross Format Comparisons": C["sky"],
    "Benchmark Scenarios": C["violet"],
    "Gold Median Time": C["violet"],
    "Mart Median Time": C["cyan"],
    "Observed Speedup": C["cyan"]
}

category_colors = {

    "sla_status": {
        "ON_TIME": C["emerald"],
        "LATE": C["rose"]
    },

    "order_status": {
        "RECEIVED": C["emerald"],
        "PARTIALLY_RECEIVED": C["sky"],
        "PENDING": C["amber"],
        "CANCELLED": C["rose"]
    },

    "movement_type": {
        "SALE": C["sky"],
        "RECEIPT": C["emerald"],
        "RETURN": C["amber"],
        "DAMAGE": C["rose"],
        "ADJUSTMENT": C["violet"]
    },

    "transport_mode": {
        "Air": C["violet"],
        "Road": C["blue"],
        "Sea": C["teal"]
    },

    "department": {
        "Operations": C["blue"],
        "Marketing": C["violet"],
        "Logistics": C["teal"],
        "Finance": C["sky"],
        "Administration": C["amber"]
    },

    "transaction_type": {
        "WAREHOUSE_EXPENSE": C["orange"],
        "MARKETING_EXPENSE": C["violet"],
        "INVENTORY_LOSS": C["rose"],
        "ADMIN_EXPENSE": C["amber"],
        "SHIPPING_EXPENSE": C["blue"],
        "PAYMENT_PROCESSING_FEE": C["teal"],
        "OTHER_INCOME": C["emerald"]
    },

    "warehouse_id": {
        "WH001": C["sky"],
        "WH002": C["teal"],
        "WH003": C["violet"],
        "WH004": C["blue"],
        "WH005": C["orchid"]
    }
}

design = {
    "name": "NexusDW Premium",
    "version": "2.0.0",

    "colors": colors,
    "pages": pages,
    "measure_colors": measure_colors,
    "category_colors": category_colors,

    "layout": {
        "width": 1600,
        "height": 900,
        "margin": 24,
        "gap": 16,
        "header_height": 72,
        "footer_height": 26,
        "card_height": 112,
        "card_radius": 10,
        "visual_radius": 12
    },

    "typography": {
        "family": "Segoe UI",
        "heading_family": "Segoe UI Semibold",
        "page_title": 28,
        "page_subtitle": 12,
        "kpi_value": 32,
        "kpi_label": 13,
        "chart_title": 15,
        "axis_label": 11,
        "legend": 11,
        "footnote": 10
    },

    "formatting": {
        "integer": "#,##0",
        "decimal": "#,##0.00",
        "percentage": "0.00%",
        "currency": "GBP",
        "currency_decimals": 2,
        "exact_kpi_counts": True
    },

    "reporting_period": {
        "start": "2009-12-01",
        "end": "2011-12-09",
        "partial_final_month": True
    }
}

write_json(
    DESIGN / "design_tokens.json",
    design
)

# Generate the reusable premium Power BI theme.

def solid(value):
    return {"solid": {"color": value}}

theme = {
    "name": "NexusDW Premium V2",

    "dataColors": [
        C["sky"],
        C["violet"],
        C["teal"],
        C["amber"],
        C["blue"],
        C["orchid"],
        C["emerald"],
        C["rose"],
        C["orange"],
        C["indigo"],
        C["cyan"],
        C["slate"]
    ],

    "background": C["canvas"],
    "foreground": C["text_primary"],
    "tableAccent": C["sky"],

    "good": C["emerald"],
    "neutral": C["amber"],
    "bad": C["rose"],

    "maximum": C["sky"],
    "center": C["slate"],
    "minimum": C["teal"],
    "null": C["slate"],

    "textClasses": {
        "callout": {
            "fontFace": "Segoe UI Semibold",
            "fontSize": 32,
            "color": C["text_primary"]
        },

        "title": {
            "fontFace": "Segoe UI Semibold",
            "fontSize": 15,
            "color": C["text_primary"]
        },

        "header": {
            "fontFace": "Segoe UI Semibold",
            "fontSize": 12,
            "color": C["text_secondary"]
        },

        "label": {
            "fontFace": "Segoe UI",
            "fontSize": 11,
            "color": C["text_secondary"]
        }
    },

    "visualStyles": {
        "*": {
            "*": {
                "background": [{
                    "show": True,
                    "color": solid(C["visual"]),
                    "transparency": 0
                }],

                "border": [{
                    "show": True,
                    "color": solid(C["border"])
                }],

                "title": [{
                    "show": True,
                    "fontColor": solid(C["text_primary"]),
                    "fontSize": 15,
                    "fontFamily": "Segoe UI Semibold"
                }]
            }
        },

        "page": {
            "*": {
                "background": [{
                    "color": solid(C["canvas"]),
                    "transparency": 0
                }]
            }
        }
    }
}

write_json(
    DESIGN / "NexusDW-Premium-V2.json",
    theme
)

# Validate design colors and contrast.

def luminance(hex_color):

    value = hex_color.lstrip("#")

    rgb = [
        int(value[i:i+2], 16) / 255
        for i in (0, 2, 4)
    ]

    linear = [
        channel / 12.92
        if channel <= 0.04045
        else ((channel + 0.055) / 1.055) ** 2.4
        for channel in rgb
    ]

    return sum(
        channel * weight
        for channel, weight in zip(
            linear, [0.2126, 0.7152, 0.0722]
        )
    )

def contrast(first, second):

    a, b = sorted(
        [luminance(first), luminance(second)],
        reverse=True
    )

    return (a + 0.05) / (b + 0.05)

contrast_results = []

print("NEXUSDW PREMIUM DESIGN SYSTEM V2")
print("=" * 75)

for foreground in [
    "text_primary",
    "text_secondary",
    "text_muted"
]:

    for background in [
        "canvas",
        "visual",
        "elevated"
    ]:

        ratio = contrast(
            C[foreground],
            C[background]
        )

        passed = ratio >= 4.5

        contrast_results.append({
            "foreground": foreground,
            "background": background,
            "ratio": round(ratio, 2),
            "passed": passed
        })

        print(
            f"{foreground:<20} "
            f"{background:<15} "
            f"{ratio:>6.2f}:1 | "
            f"{'PASS' if passed else 'FAIL'}"
        )

if not all(row["passed"] for row in contrast_results):
    raise ValueError("Text contrast validation failed")

assert len(pages) == 7
assert len(measure_colors) == 47

summary = {
    "design_version": "2.0.0",
    "color_tokens": len(colors),
    "page_identities": len(pages),
    "measure_color_mappings": len(measure_colors),
    "category_color_groups": len(category_colors),
    "category_color_mappings": sum(
        len(group)
        for group in category_colors.values()
    ),
    "contrast_checks": len(contrast_results),
    "contrast_checks_passed": sum(
        row["passed"] for row in contrast_results
    ),
    "contrast_details": contrast_results,
    "backup_path": str(BACKUP),
    "theme_generated": True,
    "theme_applied": False,
    "status": "PASSED"
}

write_json(
    DESIGN / "design_validation.json",
    summary
)

print("=" * 75)
print(f"Color tokens: {len(colors)}")
print(f"Page identities: {len(pages)}")
print(f"Measure color mappings: {len(measure_colors)}")
print(f"Category color groups: {len(category_colors)}")
print(f"Category color mappings: {summary['category_color_mappings']}")
print("Text contrast validation: 9/9 PASSED")
print()
print(f"Project backup: {BACKUP}")
print(f"Design tokens: {DESIGN / 'design_tokens.json'}")
print(f"Premium theme: {DESIGN / 'NexusDW-Premium-V2.json'}")
print()
print("Premium V2 design system created successfully.")
print("Existing Power BI report preserved.")
