from pathlib import Path
from datetime import datetime
from PIL import Image
import shutil
import re

ROOT = Path.cwd()
SOURCE = Path(r"D:\photo")
DESTINATION = ROOT / "docs/screenshots"

if not SOURCE.is_dir():
    raise FileNotFoundError("D:/photo folder not found")

DESTINATION.mkdir(parents=True, exist_ok=True)

BACKUP = (
    ROOT / "data/processed/release_backups"
    / ("gallery_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
)

BACKUP.mkdir(parents=True, exist_ok=True)

print("=" * 75)
print("NEXUSDW AUTOMATED SCREENSHOT GALLERY")
print("=" * 75)

mapping = [
    ("143705", "landing-dark", "Landing page - Dark"),
    ("143715", "landing-light", "Landing page - Light"),
    ("143735", "executive-overview-light", "Executive overview - Light"),
    ("143750", "executive-overview-dark", "Executive overview - Dark"),
    ("143816", "sales-analytics", "Sales analytics"),
    ("143843", "sql-workspace", "SQL workspace editor"),
    ("143908", "performance", "Performance laboratory"),
    ("143936", "historical-replay", "Historical replay"),
    ("144301", "powerbi-executive", "Power BI - Executive overview"),
    ("144312", "powerbi-sales", "Power BI - Sales"),
    ("144323", "powerbi-inventory", "Power BI - Inventory"),
    ("144332", "powerbi-logistics", "Power BI - Logistics"),
    ("144342", "powerbi-finance", "Power BI - Finance"),
    ("144351", "powerbi-procurement", "Power BI - Procurement"),
    ("144359", "powerbi-engineering", "Power BI - Engineering"),
]

extensions = {
    ".png", ".jpg", ".jpeg", ".webp", ".bmp"
}

photos = [
    path for path in SOURCE.rglob("*")
    if path.is_file()
    and path.suffix.lower() in extensions
]

print(f"Source folder: {SOURCE}")
print(f"Images discovered: {len(photos)}")

captured = {}
missing = []

# ==========================================================
# AUTOMATIC SCREENSHOT ORGANIZATION
# ==========================================================

for timestamp, filename, title in mapping:

    matches = [
        path for path in photos
        if timestamp in path.stem
    ]

    if not matches:
        missing.append(filename)
        print(f"SKIPPED: {filename} - timestamp not found")
        continue

    if len(matches) > 1:
        missing.append(filename)
        print(f"SKIPPED: {filename} - multiple matching files")
        continue

    original = matches[0]
    destination = DESTINATION / f"{filename}.webp"

    if destination.exists():
        shutil.copy2(
            destination,
            BACKUP / destination.name
        )

    with Image.open(original) as image:

        image = image.convert("RGB")

        image.thumbnail(
            (1920, 1080),
            Image.Resampling.LANCZOS
        )

        image.save(
            destination,
            format="WEBP",
            quality=94,
            method=6,
        )

    captured[filename] = {
        "title": title,
        "path": destination.name,
        "size": destination.stat().st_size,
    }

    print(
        f"COPIED: {original.name}"
        f" -> {destination.name}"
    )

if not captured:
    raise RuntimeError(
        "No matching screenshots found. "
        "Check the original filenames in D:/photo."
    )

# ==========================================================
# SCREENSHOT GALLERY DOCUMENTATION
# ==========================================================

gallery_path = ROOT / "docs/SCREENSHOTS.md"

if gallery_path.exists():
    shutil.copy2(
        gallery_path,
        BACKUP / gallery_path.name
    )

gallery = [
    "# NexusDW - Project Gallery",
    "",
    "Genuine screenshots of the deployed NexusDW platform",
    "and its Power BI reports.",
    "",
    "[Explore the live platform](https://nexusdw.pages.dev)",
    "",
    "---",
    "",
    "## Interactive Web Platform",
    "",
]

for key, item in captured.items():

    if key.startswith("powerbi-"):
        continue

    gallery.extend([
        f"### {item['title']}",
        "",
        f"![{item['title']}](screenshots/{item['path']})",
        "",
    ])

gallery.extend([
    "---",
    "",
    "## Power BI Dashboards",
    "",
])

for key, item in captured.items():

    if not key.startswith("powerbi-"):
        continue

    gallery.extend([
        f"### {item['title']}",
        "",
        f"![{item['title']}](screenshots/{item['path']})",
        "",
    ])

gallery.extend([
    "---",
    "",
    "## Notes",
    "",
    "- Retail data is historical.",
    "- Operational datasets are simulated.",
    "- SQL editor screenshots demonstrate the interface.",
    "- Benchmark results are specific to the recorded environment.",
    "- Local and cloud benchmark measurements may differ.",
    "- Historical replay is not live event streaming.",
    "",
])

gallery_path.write_text(
    "\n".join(gallery),
    encoding="utf-8"
)

print("CREATED: docs/SCREENSHOTS.md")

# ==========================================================
# PREMIUM README SHOWCASE
# ==========================================================

readme = ROOT / "README.md"

if not readme.exists():
    raise FileNotFoundError("README.md not found")

shutil.copy2(readme, BACKUP / "README.md")

content = readme.read_text(encoding="utf-8-sig")

start_marker = "<!-- NEXUSDW_SHOWCASE_START -->"
end_marker = "<!-- NEXUSDW_SHOWCASE_END -->"

showcase = [
    start_marker,
    "",
    "## Platform showcase",
    "",
]

if "landing-dark" in captured:

    showcase.extend([
        '<p align="center">',
        '  <a href="https://nexusdw.pages.dev">',
        '    <img src="docs/screenshots/landing-dark.webp" '
        'width="100%" alt="NexusDW landing page" />',
        '  </a>',
        '</p>',
        "",
    ])

if "landing-light" in captured:

    showcase.extend([
        "<details>",
        "<summary>View light theme</summary>",
        "",
        "![Light theme](docs/screenshots/landing-light.webp)",
        "",
        "</details>",
        "",
    ])

featured = [
    "executive-overview-dark",
    "sales-analytics",
    "sql-workspace",
    "performance",
    "historical-replay",
    "powerbi-executive",
]

featured = [
    name for name in featured
    if name in captured
]

showcase.append("<table>")

for index in range(0, len(featured), 2):

    showcase.append("  <tr>")

    for name in featured[index:index + 2]:

        item = captured[name]

        showcase.extend([
            '    <td width="50%" align="center">',
            f"      <strong>{item['title']}</strong><br/>",
            f'      <img src="docs/screenshots/{item["path"]}" '
            f'width="100%" alt="{item["title"]}" />',
            "    </td>",
        ])

    showcase.append("  </tr>")

showcase.extend([
    "</table>",
    "",
    "**[View the complete website and Power BI gallery](docs/SCREENSHOTS.md)**",
    "",
    end_marker,
    "",
])

showcase = "\n".join(showcase)

# Replace an existing showcase instead of duplicating it.

pattern = (
    re.escape(start_marker)
    + r".*?"
    + re.escape(end_marker)
)

if re.search(pattern, content, flags=re.S):

    content = re.sub(
        pattern,
        lambda match: showcase,
        content,
        flags=re.S,
        count=1,
    )

elif "## Overview" in content:

    content = content.replace(
        "## Overview",
        showcase + "\n---\n\n## Overview",
        1,
    )

else:

    content += "\n\n" + showcase

readme.write_text(content, encoding="utf-8")

print("UPDATED: README.md")

# ==========================================================
# FINAL SCREENSHOT VALIDATION
# ==========================================================

total = 0

for item in captured.values():

    path = DESTINATION / item["path"]

    with Image.open(path) as image:
        image.verify()

    total += path.stat().st_size

website_count = sum(
    not name.startswith("powerbi-")
    for name in captured
)

powerbi_count = sum(
    name.startswith("powerbi-")
    for name in captured
)

print("=" * 75)
print("NEXUSDW SCREENSHOT GALLERY COMPLETED")
print("=" * 75)
print(f"Website screenshots: {website_count}")
print(f"Power BI screenshots: {powerbi_count}")
print(f"Total screenshots: {len(captured)}/15")
print(f"Gallery size: {total / 1024**2:.2f} MiB")
print("Original photographs: PRESERVED")
print("README showcase: UPDATED")
print("Complete gallery: CREATED")
print("Image validation: PASSED")
print(f"Backup: {BACKUP}")

if missing:

    print("\nScreenshots not included:")

    for name in missing:
        print(f"  - {name}")

print("=" * 75)
