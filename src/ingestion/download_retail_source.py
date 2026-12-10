from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import hashlib
import requests

ROOT = Path(__file__).resolve().parents[2]

DESTINATION = (
    ROOT / "data/raw/real/online_retail_II.xlsx"
)

SOURCE_URL = (
    "https://archive.ics.uci.edu/static/public/"
    "502/online+retail+ii.zip"
)

EXPECTED_SHA256 = (
    "bcbe73b35f5b7babf197fb0cb983a11f"
    "5d9ff929078d4aa53d171b1f2df2e980"
)

def checksum(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    DESTINATION.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    if DESTINATION.exists():
        if checksum(DESTINATION) != EXPECTED_SHA256:
            raise RuntimeError(
                "Existing source checksum mismatch"
            )

        print("Existing retail source: VERIFIED")
        return

    print("Downloading UCI Online Retail II...")

    response = requests.get(
        SOURCE_URL,
        timeout=(30, 300),
    )

    response.raise_for_status()

    with ZipFile(BytesIO(response.content)) as archive:
        candidates = [
            name for name in archive.namelist()
            if Path(name).name.lower()
            == "online_retail_ii.xlsx"
        ]

        if len(candidates) != 1:
            raise RuntimeError(
                "Unexpected source archive structure"
            )

        content = archive.read(candidates[0])

    digest = hashlib.sha256(content).hexdigest()

    if digest != EXPECTED_SHA256:
        raise RuntimeError(
            "Downloaded workbook checksum mismatch"
        )

    temporary = DESTINATION.with_suffix(".xlsx.tmp")

    temporary.write_bytes(content)
    temporary.replace(DESTINATION)

    print("Source download: PASSED")
    print(f"Bytes: {len(content):,}")
    print(f"SHA256: {digest}")

if __name__ == "__main__":
    main()
