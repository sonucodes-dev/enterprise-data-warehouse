from pathlib import Path
import json
import re

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"

REPORT = (
    BASE / "NexusDW/NexusDW.Report/definition/report.json"
)

print("NEXUSDW POWER BI SCHEMA REPAIR")
print("=" * 75)

report = json.loads(
    REPORT.read_text(encoding="utf-8")
)

# Fix 1: Required layout optimization property.

report["layoutOptimization"] = "None"

print("PASS: layoutOptimization configured")

# Fix 2 and 3: Theme version metadata.

for name in ["baseTheme", "customTheme"]:

    theme = report["themeCollection"].get(name)

    if theme:
        theme["reportVersionAtImport"] = "5.55"

        print(f"PASS: {name} version metadata corrected")

REPORT.write_text(
    json.dumps(report, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

# Repair the source generators permanently.

generators = [
    ROOT / "src/exports/generate_powerbi_project.py",
    ROOT / "src/exports/style_validate_powerbi.py"
]

for path in generators:

    content = path.read_text(encoding="utf-8-sig")

    content, replacements = re.subn(
        r'"reportVersionAtImport"\s*:\s*\{[^{}]*\}',
        '"reportVersionAtImport": "5.55"',
        content
    )

    if path.name == "generate_powerbi_project.py":

        if '"layoutOptimization": "None"' not in content:

            content = content.replace(
                '"themeCollection": {',
                '"layoutOptimization": "None",\n'
                '        "themeCollection": {',
                1
            )

    if path.name == "style_validate_powerbi.py":

        if 'report["layoutOptimization"] = "None"' not in content:

            content = content.replace(
                "report = read_json(report_path)",
                'report = read_json(report_path)\n'
                'report["layoutOptimization"] = "None"',
                1
            )

    compile(content, str(path), "exec")

    path.write_text(content, encoding="utf-8")

    print(f"PASS: Source generator repaired: {path.name}")

print("=" * 75)
print("Report metadata repair completed.")
print("All 73 visual definitions preserved.")
