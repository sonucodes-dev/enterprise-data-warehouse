from pathlib import Path
import subprocess
import json
import shutil
import re
from datetime import datetime

ROOT = Path.cwd()
WEB = ROOT / "apps/web"
SRC = WEB / "src"

BACKUP = (
    ROOT / "data/processed/web_source_backups"
    / ("production_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
)

BACKUP.mkdir(parents=True, exist_ok=True)

for name in ["package.json", "package-lock.json"]:
    shutil.copy2(WEB / name, BACKUP / name)

shutil.copytree(SRC, BACKUP / "src")

print("=" * 75)
print("NEXUSDW PRODUCTION OPTIMIZATION")
print("=" * 75)

# ==========================================================
# 301 - DISCOVER STABLE DUCKDB VERSION
# ==========================================================

npm = shutil.which("npm.cmd") or shutil.which("npm")

if not npm:
    raise RuntimeError("npm executable unavailable")

def npm_run(*args, capture=False):
    result = subprocess.run(
        [npm, *args],
        cwd=WEB,
        check=True,
        capture_output=capture,
        text=True,
    )
    return result.stdout.strip() if capture else None

versions = json.loads(
    npm_run(
        "view",
        "@duckdb/duckdb-wasm",
        "versions",
        "--json",
        capture=True,
    )
)

stable = [
    version
    for version in versions
    if re.fullmatch(r"\d+\.\d+\.\d+", version)
]

if not stable:
    raise RuntimeError("No stable DuckDB versions found")

version = max(
    stable,
    key=lambda value: tuple(map(int, value.split(".")))
)

print(f"Selected stable DuckDB-Wasm version: {version}")

npm_run(
    "install",
    "--save-exact",
    f"@duckdb/duckdb-wasm@{version}",
)

package = json.loads(
    (WEB / "node_modules/@duckdb/duckdb-wasm/package.json")
    .read_text(encoding="utf-8")
)

assert package["version"] == version

print("PASS: Stable DuckDB dependency installed")

# ==========================================================
# 302 - VERSION-MATCHED WASM CDN DELIVERY
# ==========================================================

path = SRC / "lib/duckdb.ts"

content = path.read_text(encoding="utf-8-sig")

# Remove only WASM imports. Keep local worker assets.

content = re.sub(
    r"import\s+wasmMvp\s+from\s+"
    r"['\"][^'\"]+\.wasm\?url['\"];?",
    "",
    content,
)

content = re.sub(
    r"import\s+wasmEh\s+from\s+"
    r"['\"][^'\"]+\.wasm\?url['\"];?",
    "",
    content,
)

if "mainModule: wasmMvp" not in content:
    raise RuntimeError("Expected MVP bundle definition missing")

if "mainModule: wasmEh" not in content:
    raise RuntimeError("Expected EH bundle definition missing")

cdn = (
    "https://cdn.jsdelivr.net/npm/"
    f"@duckdb/duckdb-wasm@{version}/dist/"
)

content = content.replace(
    "mainModule: wasmMvp",
    f"mainModule: '{cdn}duckdb-mvp.wasm'",
)

content = content.replace(
    "mainModule: wasmEh",
    f"mainModule: '{cdn}duckdb-eh.wasm'",
)

path.write_text(content, encoding="utf-8")

print("PASS: Version-matched CDN binaries configured")
print("PASS: Local JavaScript workers retained")

# ==========================================================
# 303 - LAZY LOAD THE WORKSPACE
# ==========================================================

path = SRC / "App.tsx"

content = path.read_text(encoding="utf-8-sig")

pattern = (
    r"import\s+Workspace\s+from\s+"
    r"['\"]\./pages/Workspace['\"];?"
)

if re.search(pattern, content):

    content = re.sub(pattern, "", content, count=1)

    content = (
        "import { lazy, Suspense } from 'react'\n"
        + content
    )

    content = content.replace(
        "export default function App",
        """const Workspace = lazy(
  () => import('./pages/Workspace')
)

export default function App""",
        1,
    )

    content = content.replace(
        "element={<Workspace />}",
        """element={
          <Suspense fallback={
            <div style={{padding: '40px'}}>
              Loading workspace...
            </div>
          }>
            <Workspace />
          </Suspense>
        }""",
        1,
    )

    path.write_text(content, encoding="utf-8")

    print("PASS: Workspace route lazy-loaded")

else:
    print("Workspace import already changed or requires review")

# ==========================================================
# REMOVE DEVELOPMENT PREVIEW ROUTE
# ==========================================================

content = path.read_text(encoding="utf-8-sig")

content = re.sub(
    r'<Route\s+path=["\']/design-preview["\']'
    r'\s+element=\{<DesignPreview\s*/>\}\s*/>',
    "",
    content,
)

if "<DesignPreview" not in content:
    content = re.sub(
        r"import\s+DesignPreview\s+from\s+"
        r"['\"][^'\"]+['\"];?",
        "",
        content,
    )

path.write_text(content, encoding="utf-8")

print("Development preview route cleanup completed")

# ==========================================================
# 304 - CLOUDFLARE SPA AND HTTP HEADERS
# ==========================================================

public = WEB / "public"

(public / "_redirects").write_text(
    "/* /index.html 200\n",
    encoding="utf-8",
)

(public / "_headers").write_text(
    """/*
  X-Content-Type-Options: nosniff
  X-Frame-Options: DENY
  Referrer-Policy: strict-origin-when-cross-origin
  Permissions-Policy: camera=(), microphone=(), geolocation=()

/assets/*
  Cache-Control: public, max-age=31536000, immutable

/data/*
  Cache-Control: public, max-age=300
""",
    encoding="utf-8",
)

print("PASS: Cloudflare SPA routing configured")
print("PASS: Basic security headers configured")
print("PASS: Static asset cache policies configured")

# ==========================================================
# DOCUMENT PRODUCTION DEPENDENCIES
# ==========================================================

document = ROOT / "docs/deployment"

document.mkdir(parents=True, exist_ok=True)

(document / "wasm_delivery.md").write_text(
    f"""# DuckDB-Wasm delivery

Installed version: {version}

The application bundles its JavaScript workers locally.
WebAssembly binaries are retrieved from version-pinned
jsDelivr distribution URLs.

CDN base:

{cdn}

This avoids the Cloudflare Pages individual static asset
limit of 25 MiB.

The Parquet extension may require access to the official
DuckDB extension distribution service.

SQL queries execute in the visitor's browser.
No private PostgreSQL connection is exposed.

Limitations:

- First initialization requires network access.
- CDN availability is an external dependency.
- Browser SQL runtime tests are required after upgrades.
- This configuration is not fully offline.
- Version pinning does not independently verify CDN contents.
""",
    encoding="utf-8",
)

print("PASS: WASM deployment documentation generated")

print("=" * 75)
print("PRODUCTION SOURCE OPTIMIZATION COMPLETED")
print(f"Backup: {BACKUP}")
print("=" * 75)
