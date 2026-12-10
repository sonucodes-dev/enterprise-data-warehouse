from pathlib import Path
from datetime import datetime, timezone
import json
import subprocess
import sys
import shutil
import os

ROOT = Path(__file__).resolve().parents[2]

BASE = ROOT / "reports/powerbi"
DESIGN = BASE / "design_system"
PROJECT = BASE / "NexusDW"

VALIDATOR = (
    ROOT / "src/exports/validate_premium_powerbi.py"
)

print("NEXUSDW FINAL COMPATIBILITY CORRECTION")
print("=" * 80)

# 1. Correct the escaped regular expression.

content = VALIDATOR.read_text(
    encoding="utf-8-sig"
)

incorrect = r'(?m)^\\s*isHidden\\s*$'
correct = r'(?m)^\s*isHidden\s*$'

if incorrect in content:

    content = content.replace(
        incorrect,
        correct
    )

    compile(content, str(VALIDATOR), "exec")

    shutil.copy2(
        VALIDATOR,
        DESIGN / "validator_before_regex_fix.py.bak"
    )

    VALIDATOR.write_text(
        content,
        encoding="utf-8"
    )

    print("PASS: Hidden date table regex corrected")

elif correct in content:

    print("PASS: Hidden date table regex already correct")

else:

    raise RuntimeError(
        "Expected validator regex not found"
    )

# 2. Rerun the complete premium quality gate.

print()
print("REVALIDATING PREMIUM V2 REPORT")
print("=" * 80)

result = subprocess.run(
    [
        sys.executable,
        "-m",
        "src.exports.validate_premium_powerbi"
    ],
    cwd=ROOT
)

validation = json.loads(
    (
        DESIGN / "premium_final_validation.json"
    ).read_text(encoding="utf-8")
)

counts = validation["counts"]
errors = validation["errors"]

# 3. Require all structural and regression checks.

required = {
    "pages": 7,
    "visuals": 122,
    "cards": 36,
    "charts": 27,
    "slicers": 9,
    "tables": 1,
    "textboxes": 49,
    "business_tables": 16,
    "automatic_date_tables": 9,
    "model_tables": 25,
    "measures": 47,
    "bindings_preserved": 73,
    "unchanged_tmdl_files": 28,
    "overlaps": 0,
    "schema_failed": 0
}

for key, expected in required.items():

    actual = counts.get(key, 0)

    if actual != expected:

        raise RuntimeError(
            f"Quality gate blocked: {key}: "
            f"expected {expected}, found {actual}"
        )

# 4. Allow only the two known unavailable schemas.

known_unavailable = {
    (
        "NexusDW.Report/definition/pages/"
        "c31b4dbcfc59e52c4f1d/visuals/"
        "dd72e7a767d1b7eac398/visual.json"
    ),
    "NexusDW.Report/definition/report.json"
}

unavailable_files = {
    item["file"].replace("\\", "/")
    for item in validation["schema_details"]
    if item["status"] == "UNAVAILABLE"
}

unexpected_unavailable = (
    unavailable_files - known_unavailable
)

if unexpected_unavailable:

    raise RuntimeError(
        f"Unexpected unavailable schemas: "
        f"{unexpected_unavailable}"
    )

allowed_errors = {
    "Schema unavailable: " + item
    for item in known_unavailable
}

blocking_errors = [
    error
    for error in errors
    if error.replace("\\", "/")
    not in allowed_errors
]

if blocking_errors:

    raise RuntimeError(
        f"Blocking validation errors: "
        f"{blocking_errors}"
    )

if result.returncode != 0 and not unavailable_files:

    raise RuntimeError(
        "Unexpected validator exit status"
    )

# 5. Record the controlled release decision.

status = (
    "DESKTOP_TEST_ALLOWED_WITH_SCHEMA_LIMITATIONS"
    if unavailable_files
    else "STATIC_VALIDATION_PASSED"
)

summary = {
    "project": "NexusDW",
    "design_version": "2.0.0",
    "validated_at_utc": datetime.now(
        timezone.utc
    ).isoformat(),
    "status": status,
    "business_tables": 16,
    "automatic_date_tables": 9,
    "total_model_tables": 25,
    "analytical_bindings_preserved": 73,
    "total_visuals": 122,
    "schema_files_passed": counts.get(
        "schema_passed", 0
    ),
    "schema_files_failed": counts.get(
        "schema_failed", 0
    ),
    "schema_files_unavailable": sorted(
        unavailable_files
    ),
    "schema_validation_complete": (
        not unavailable_files
    ),
    "blocking_errors": blocking_errors,
    "desktop_test_allowed": True,
    "desktop_rendering_verified": False,
    "slicer_interactions_verified": False
}

output = DESIGN / "premium_release_preflight.json"

output.write_text(
    json.dumps(summary, indent=2),
    encoding="utf-8"
)

print()
print("=" * 80)
print("NEXUSDW PREMIUM V2 RELEASE PREFLIGHT")
print("=" * 80)

print("Business tables: 16/16")
print("Automatic date tables: 9/9")
print("Analytical bindings preserved: 73/73")
print("Total visual elements: 122")
print("Unchanged TMDL files: 28/28")
print("Visual overlaps: 0")
print("Actual schema validation failures: 0")
print(f"Unavailable schemas: {len(unavailable_files)}")
print(f"Blocking errors: {len(blocking_errors)}")
print(f"Release status: {status}")

# 6. Open the redesigned project for runtime testing.

entry = PROJECT / "NexusDW.pbip"

if not entry.is_file():
    raise FileNotFoundError(entry)

print()
print("Launching NexusDW Premium V2...")

os.startfile(str(entry))

print("Power BI Desktop launch requested.")
print("Final runtime verification pending.")
