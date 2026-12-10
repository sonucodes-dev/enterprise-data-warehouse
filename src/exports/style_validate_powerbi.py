from pathlib import Path
from urllib.parse import urlparse
import json
import requests

from jsonschema.validators import validator_for
from referencing import Registry, Resource

ROOT = Path(__file__).resolve().parents[2]
BASE = ROOT / "reports/powerbi"
PROJECT = BASE / "NexusDW"
REPORT = PROJECT / "NexusDW.Report"
DEFINITION = REPORT / "definition"
PAGES = DEFINITION / "pages"

THEMES = REPORT / "StaticResources/RegisteredResources"
THEMES.mkdir(parents=True, exist_ok=True)

THEME_NAME = "NexusDW-Dark.json"

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write_json(path, content):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(content, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

theme = {
    "name": "NexusDW Enterprise Dark",
    "dataColors": [
        "#3B82F6",
        "#14B8A6",
        "#8B5CF6",
        "#F59E0B",
        "#22C55E",
        "#EF4444",
        "#06B6D4",
        "#EC4899"
    ],
    "background": "#080F1E",
    "foreground": "#F1F5F9",
    "tableAccent": "#3B82F6",
    "good": "#22C55E",
    "neutral": "#F59E0B",
    "bad": "#EF4444",
    "maximum": "#3B82F6",
    "center": "#64748B",
    "minimum": "#14B8A6",
    "null": "#475569",
    "textClasses": {
        "callout": {
            "fontFace": "Segoe UI",
            "fontSize": 28,
            "color": "#F1F5F9"
        },
        "title": {
            "fontFace": "Segoe UI Semibold",
            "fontSize": 13,
            "color": "#F1F5F9"
        },
        "header": {
            "fontFace": "Segoe UI",
            "fontSize": 12,
            "color": "#CBD5E1"
        },
        "label": {
            "fontFace": "Segoe UI",
            "fontSize": 11,
            "color": "#94A3B8"
        }
    },
    "visualStyles": {
        "*": {
            "*": {
                "background": [{
                    "show": True,
                    "color": {
                        "solid": {
                            "color": "#111C30"
                        }
                    },
                    "transparency": 0
                }],
                "border": [{
                    "show": True,
                    "color": {
                        "solid": {
                            "color": "#263449"
                        }
                    }
                }],
                "title": [{
                    "show": True,
                    "fontColor": {
                        "solid": {
                            "color": "#F1F5F9"
                        }
                    },
                    "fontSize": 13,
                    "fontFamily": "Segoe UI"
                }]
            }
        },
        "page": {
            "*": {
                "background": [{
                    "color": {
                        "solid": {
                            "color": "#080F1E"
                        }
                    },
                    "transparency": 0
                }]
            }
        }
    }
}

write_json(THEMES / THEME_NAME, theme)

report_path = DEFINITION / "report.json"
report = read_json(report_path)
report["layoutOptimization"] = "None"

collection = report.setdefault("themeCollection", {})

collection["customTheme"] = {
    "name": THEME_NAME,
    "reportVersionAtImport": "5.55",
    "type": "RegisteredResources"
}

packages = report.setdefault("resourcePackages", [])

registered = next(
    (
        item for item in packages
        if item.get("name") == "RegisteredResources"
    ),
    None
)

if registered is None:
    registered = {
        "name": "RegisteredResources",
        "type": "RegisteredResources",
        "items": []
    }
    packages.append(registered)

registered["items"] = [
    item for item in registered.get("items", [])
    if item.get("name") != THEME_NAME
]

registered["items"].append({
    "name": THEME_NAME,
    "path": THEME_NAME,
    "type": "Image"
})

write_json(report_path, report)

def literal(value):
    return {
        "expr": {
            "Literal": {
                "Value": value
            }
        }
    }

def solid_color(color):
    return {
        "solid": {
            "color": literal("'" + color + "'")
        }
    }

styled_visuals = 0

for path in PAGES.glob("*/visuals/*/visual.json"):

    definition = read_json(path)

    container = definition["visual"].setdefault(
        "visualContainerObjects", {}
    )

    container["background"] = [{
        "properties": {
            "show": literal("true"),
            "color": solid_color("#111C30"),
            "transparency": literal("0D")
        }
    }]

    container["border"] = [{
        "properties": {
            "show": literal("true"),
            "color": solid_color("#263449")
        }
    }]

    titles = container.get("title", [])

    for title in titles:

        properties = title.setdefault("properties", {})

        properties["fontColor"] = solid_color("#F1F5F9")
        properties["fontSize"] = literal("13D")

    write_json(path, definition)

    styled_visuals += 1

print("NEXUSDW ENTERPRISE THEME")
print("=" * 75)
print(f"Theme generated: {THEME_NAME}")
print(f"Visuals styled: {styled_visuals}")

# Microsoft JSON schema validation.

schema_cache = {}
session = requests.Session()

def load_schema(uri):

    parsed = urlparse(uri)

    if parsed.scheme != "https":
        raise ValueError(f"Unsupported schema URI: {uri}")

    if parsed.netloc not in {
        "developer.microsoft.com",
        "json-schema.org",
        "raw.githubusercontent.com"
    }:
        raise ValueError(f"Untrusted schema host: {uri}")

    if uri not in schema_cache:

        response = session.get(uri, timeout=30)
        response.raise_for_status()

        schema_cache[uri] = response.json()

    return schema_cache[uri]

def retrieve(uri):
    return Resource.from_contents(load_schema(uri))

registry = Registry(retrieve=retrieve)

files = sorted(
    list(PROJECT.rglob("*.json"))
    + list(PROJECT.rglob("*.pbip"))
    + list(PROJECT.rglob("*.pbir"))
    + list(PROJECT.rglob("*.pbism"))
)

passed = 0
failed = 0
skipped = 0
unavailable = 0

details = []

print()
print("MICROSOFT JSON SCHEMA VALIDATION")
print("=" * 75)

for path in files:

    relative = path.relative_to(PROJECT).as_posix()

    document = read_json(path)

    uri = document.get("$schema")

    if not uri:

        skipped += 1

        details.append({
            "file": relative,
            "status": "SKIPPED_NO_SCHEMA"
        })

        continue

    try:

        schema = load_schema(uri)

        validator = validator_for(schema)(
            schema,
            registry=registry
        )

        errors = sorted(
            validator.iter_errors(document),
            key=lambda error: str(error.json_path)
        )

        if errors:

            failed += 1

            messages = [
                {
                    "path": error.json_path,
                    "message": error.message
                }
                for error in errors
            ]

            details.append({
                "file": relative,
                "status": "FAILED",
                "errors": messages
            })

            print(f"FAILED: {relative}")

            for error in messages[:3]:
                print(
                    f"  {error['path']}: "
                    f"{error['message'][:250]}"
                )

        else:

            passed += 1

            details.append({
                "file": relative,
                "status": "PASSED"
            })

    except Exception as error:

        unavailable += 1

        details.append({
            "file": relative,
            "status": "SCHEMA_UNAVAILABLE",
            "error": str(error)
        })

        print(
            f"SCHEMA UNAVAILABLE: {relative}"
        )
        print(f"  {str(error)[:250]}")

summary = {
    "theme": THEME_NAME,
    "visuals_styled": styled_visuals,
    "schema_files_passed": passed,
    "schema_files_failed": failed,
    "schema_files_skipped": skipped,
    "schema_files_unavailable": unavailable,
    "schemas_downloaded": len(schema_cache),
    "desktop_rendering_verified": False,
    "semantic_model_runtime_verified": False,
    "details": details
}

write_json(
    BASE / "powerbi_schema_validation.json",
    summary
)

print("=" * 75)
print(f"Visuals styled: {styled_visuals}")
print(f"Schema validation passed: {passed}")
print(f"Schema validation failed: {failed}")
print(f"No declared schema: {skipped}")
print(f"Schema unavailable: {unavailable}")
print(f"Microsoft schemas downloaded: {len(schema_cache)}")
print("Report: reports/powerbi/powerbi_schema_validation.json")

if failed or unavailable:
    print("STATUS: REVIEW REQUIRED")
else:
    print("STATUS: DECLARED SCHEMAS PASSED")

print("Desktop rendering validation remains pending.")
