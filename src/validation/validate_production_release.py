from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "apps/web/dist"

def require(condition, message):
    if not condition:
        raise RuntimeError(message)

def main():
    require(
        (DIST / "index.html").is_file(),
        "Production index missing",
    )

    for filename in ["_headers", "_redirects"]:
        require(
            (DIST / filename).is_file(),
            f"Missing configuration: {filename}",
        )

    catalog_path = DIST / "data/catalog.json"

    catalog = json.loads(
        catalog_path.read_text(encoding="utf-8-sig")
    )

    datasets = catalog["datasets"]

    require(
        len(datasets) == 27 and catalog["dataset_count"] == 27,
        "Public dataset count mismatch",
    )

    # Import the allowlist without requiring PyArrow
    # on the frontend deployment runner.

    import ast

    policy = ROOT / "src/validation/sanitize_public_exports.py"
    tree = ast.parse(policy.read_text(encoding="utf-8-sig"))

    approved = None

    for node in tree.body:
        if isinstance(node, ast.Assign):
            if any(
                isinstance(target, ast.Name)
                and target.id == "APPROVED"
                for target in node.targets
            ):
                approved = ast.literal_eval(node.value)

    require(approved is not None, "Public allowlist missing")

    names = {item["name"] for item in datasets}

    require(
        names == approved,
        "Unapproved public dataset detected",
    )

    expected = {catalog_path.resolve()}

    for dataset in datasets:
        name = dataset["name"]

        for extension in ["json", "parquet"]:
            metadata = dataset[extension]

            expected_url = (
                f"data/{extension}/{name}.{extension}"
            )

            require(
                metadata["url"].lstrip("/") == expected_url,
                f"Invalid dataset path: {name}",
            )

            path = DIST / expected_url

            require(path.is_file(), f"Missing file: {path.name}")

            require(
                path.stat().st_size == metadata["size_bytes"],
                f"File size mismatch: {path.name}",
            )

            digest = hashlib.sha256(
                path.read_bytes()
            ).hexdigest()

            require(
                digest == metadata["sha256"],
                f"Checksum mismatch: {path.name}",
            )

            expected.add(path.resolve())

    for name in [
        "architecture",
        "pipelines",
        "quality",
        "benchmarks",
    ]:
        path = DIST / "data/engineering" / (name + ".json")

        require(
            path.is_file(),
            f"Engineering evidence missing: {name}",
        )

        json.loads(path.read_text(encoding="utf-8-sig"))
        expected.add(path.resolve())

    actual = {
        path.resolve()
        for path in (DIST / "data").rglob("*")
        if path.is_file()
    }

    require(
        actual == expected,
        "Unexpected production data files",
    )

    files = [
        path for path in DIST.rglob("*")
        if path.is_file()
    ]

    for path in files:
        require(
            path.stat().st_size <= 25 * 1024 * 1024,
            f"Cloudflare asset limit exceeded: {path.name}",
        )

    print("PASS: 27 approved datasets")
    print("PASS: 54 analytical files verified")
    print("PASS: 4 engineering evidence files")
    print("PASS: No unexpected public data files")
    print("PASS: Cloudflare asset size limits")
    print("PASS: SPA routing configuration")
    print("PASS: HTTP header configuration")

    total = sum(path.stat().st_size for path in files)

    print(f"Production files: {len(files)}")
    print(f"Production size: {total / 1024**2:.2f} MiB")
    print("PRODUCTION RELEASE VALIDATION PASSED")

if __name__ == "__main__":
    main()
