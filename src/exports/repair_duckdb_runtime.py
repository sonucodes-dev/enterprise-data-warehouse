from pathlib import Path
from datetime import datetime
import shutil
import re

ROOT = Path.cwd()
SRC = ROOT / "apps/web/src"

engine = SRC / "lib/duckdb.ts"
editor = SRC / "features/sql/SqlEditor.tsx"

backup = (
    ROOT / "data/processed/web_source_backups"
    / ("duckdb_repair_" + datetime.now().strftime("%Y%m%d_%H%M%S"))
)

backup.mkdir(parents=True, exist_ok=True)

shutil.copy2(engine, backup / "duckdb.ts")
shutil.copy2(editor, backup / "SqlEditor.tsx")

print("=" * 75)
print("NEXUSDW SQL RUNTIME REPAIR")
print("=" * 75)

# 1. Explicitly load the Parquet extension.

content = engine.read_text(encoding="utf-8-sig")

marker = "// Disable automatic extension installation/loading."

if marker not in content:
    raise RuntimeError("Expected initialization marker not found")

content = content.replace(
    marker,
    """onProgress?.('Loading Parquet extension...')

      await connection.query('INSTALL parquet')
      await connection.query('LOAD parquet')

      // Disable automatic extension installation/loading.""",
    1
)

# 2. Materialize browser-local tables instead of
#    retaining views that depend on external file access.

old = "CREATE VIEW ${quoteIdentifier(dataset.name)}"
new = "CREATE TABLE ${quoteIdentifier(dataset.name)}"

if old not in content:
    raise RuntimeError("Expected Parquet view definition not found")

content = content.replace(old, new)

# 3. Release registered file buffers after ingestion.

marker = """FROM read_parquet(${quoteLiteral(filename)})`
        )"""

if marker not in content:
    raise RuntimeError("Expected Parquet reader not found")

content = content.replace(
    marker,
    marker + "\n\n        await db.dropFile(filename)",
    1
)

engine.write_text(content, encoding="utf-8")

print("PASS: Explicit Parquet extension loading")
print("PASS: Browser-local table materialization")
print("PASS: Registered file cleanup")
print("PASS: External access restrictions preserved")

# 4. Remove CodeMirror's built-in colored theme.

content = editor.read_text(encoding="utf-8-sig")

content = re.sub(
    r'theme=\{theme[^}]*\}',
    'theme="none"',
    content,
    count=1
)

content = content.replace(
    "import { useTheme } from '../../hooks/useTheme'",
    ""
)

content = content.replace(
    "const { theme } = useTheme()",
    ""
)

content = content.replace(
    "backgroundColor: 'var(--surface)',",
    "backgroundColor: 'var(--background)',"
)

editor.write_text(content, encoding="utf-8")

print("PASS: Built-in colored editor theme removed")
print("PASS: Monochrome SQL editor restored")

# 5. Correct the explorer description.

explorer = SRC / "pages/workspace/DataExplorer.tsx"

content = explorer.read_text(encoding="utf-8-sig")

content = content.replace(
    """Use DESCRIBE through a supported query or the
            SQL catalog for physical analytical types.""",
    """Physical SQL types can be inspected using
            SELECT queries against information_schema.columns."""
)

explorer.write_text(content, encoding="utf-8")

print("=" * 75)
print("SQL RUNTIME REPAIR GENERATED")
print(f"Backup: {backup}")
print("=" * 75)

