from pathlib import Path
import os
import subprocess
import sys

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]

load_dotenv(ROOT / ".env")

environment = os.environ.copy()
environment["DBT_ENGINE_MANAGE_STATE"] = "false"

environment["DBT_ENV_SECRET_PASSWORD"] = environment["DB_PASSWORD"]

command = [
    "dbt",
    *sys.argv[1:],
    "--project-dir", str(ROOT / "dbt"),
    "--profiles-dir", str(ROOT / "dbt")
]

result = subprocess.run(
    command,
    env=environment,
    cwd=ROOT / "dbt"
)

sys.exit(result.returncode)
