import requests
import hashlib
import time
import json
from pathlib import Path

BASE = "https://nexusdw.pages.dev"

routes = [
    "/",
    "/workspace",
    "/workspace/analytics",
    "/workspace/explorer",
    "/workspace/sql",
    "/workspace/sales",
    "/workspace/inventory",
    "/workspace/logistics",
    "/workspace/finance",
    "/workspace/procurement",
    "/workspace/architecture",
    "/workspace/pipelines",
    "/workspace/quality",
    "/workspace/performance",
    "/workspace/replay",
    "/workspace/docs",
]

session = requests.Session()
errors = []
results = []

print("=" * 75)
print("NEXUSDW PRODUCTION VERIFICATION")
print("=" * 75)

print("\nROUTE VALIDATION")

for route in routes:
    start = time.perf_counter()

    try:
        response = session.get(BASE + route, timeout=30)
        elapsed = round((time.perf_counter() - start) * 1000, 2)

        passed = (
            response.status_code == 200
            and "NexusDW" in response.text
            and response.url.startswith("https://")
        )

        results.append({
            "route": route,
            "status": response.status_code,
            "response_ms": elapsed,
            "passed": passed,
        })

        print(f"{'PASS' if passed else 'FAIL'}: {route} | {elapsed} ms")

        if not passed:
            errors.append(route)

    except requests.RequestException:
        errors.append(route)
        print(f"FAIL: {route}")

print("\nSECURITY HEADER VALIDATION")

response = session.get(BASE, timeout=30)

headers = {
    "X-Content-Type-Options": "nosniff",
    "X-Frame-Options": "DENY",
    "Referrer-Policy": "strict-origin-when-cross-origin",
    "Permissions-Policy": None,
}

for name, expected in headers.items():
    actual = response.headers.get(name)

    passed = bool(actual) and (
        expected is None
        or actual.lower() == expected.lower()
    )

    print(f"{'PASS' if passed else 'FAIL'}: {name}")

    if not passed:
        errors.append(name)

print("\nPUBLIC DATA INTEGRITY")

from src.validation.sanitize_public_exports import APPROVED

response = session.get(
    BASE + "/data/catalog.json",
    timeout=30,
)
response.raise_for_status()
catalog = response.json()

datasets = catalog["datasets"]

assert len(datasets) == 27
assert catalog["dataset_count"] == 27
assert {item["name"] for item in datasets} == APPROVED

verified_files = 0

for dataset in datasets:
    name = dataset["name"]

    for extension in ["json", "parquet"]:
        metadata = dataset[extension]
        expected_path = f"data/{extension}/{name}.{extension}"

        assert metadata["url"].lstrip("/") == expected_path

        response = session.get(
            BASE + "/" + expected_path,
            timeout=60,
        )
        response.raise_for_status()

        digest = hashlib.sha256(response.content).hexdigest()

        if (
            digest != metadata["sha256"]
            or len(response.content) != metadata["size_bytes"]
        ):
            errors.append(expected_path)
            print(f"FAIL: {expected_path}")
        else:
            verified_files += 1

    print(f"CHECKED: {name}")

print("\nENGINEERING EVIDENCE")

for name in ["architecture", "pipelines", "quality", "benchmarks"]:
    response = session.get(
        f"{BASE}/data/engineering/{name}.json",
        timeout=30,
    )
    response.raise_for_status()
    response.json()
    print(f"PASS: {name}")

print("\nRESTRICTED FILE ACCESS")

for path in [
    "/.env",
    "/.git/config",
    "/dbt/profiles.yml",
    "/data/json/analytics_04_customer_rfm_segmentation.json",
    "/data/parquet/analytics_04_customer_rfm_segmentation.parquet",
]:
    response = session.get(BASE + path, timeout=30)

    # SPA fallback may return index.html with HTTP 200.
    blocked = (
        response.status_code in [403, 404]
        or (
            response.status_code == 200
            and "text/html" in response.headers.get("Content-Type", "")
            and "NexusDW" in response.text
        )
    )

    print(f"{'PASS' if blocked else 'REVIEW'}: {path}")

    if not blocked:
        errors.append(path)

print("\nHTTP RESPONSE PERFORMANCE")

timings = [
    item["response_ms"]
    for item in results
    if item["passed"]
]

average = round(sum(timings) / len(timings), 2) if timings else None

summary = {
    "website": BASE,
    "routes_tested": len(routes),
    "routes_passed": len(timings),
    "analytical_files_verified": verified_files,
    "average_http_response_ms": average,
    "errors": errors,
    "status": "PASSED" if not errors else "REVIEW_REQUIRED",
}

output = Path("reports/production_verification.json")
output.write_text(json.dumps(summary, indent=2), encoding="utf-8")

print("=" * 75)
print(json.dumps(summary, indent=2))
print("=" * 75)

if errors:
    raise SystemExit(1)

print("NEXUSDW PRODUCTION VERIFICATION PASSED")
