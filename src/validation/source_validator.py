import hashlib

from src.utils.config_loader import ROOT, load_source_config


def validate_source():
    config = load_source_config()
    file_path = ROOT / config["file_path"]

    if not file_path.is_file():
        raise FileNotFoundError(file_path)

    if file_path.stat().st_size != config["file_size_bytes"]:
        raise ValueError("Dataset file size mismatch.")

    with file_path.open("rb") as file:
        actual_checksum = hashlib.file_digest(
            file, "sha256"
        ).hexdigest()

    if actual_checksum != config["sha256"].lower():
        raise ValueError("Dataset checksum mismatch.")

    print("Source:", config["source_name"])
    print("File existence: PASSED")
    print("File size validation: PASSED")
    print("Checksum validation: PASSED")
    print("Dataset integrity: VERIFIED")

    return file_path


if __name__ == "__main__":
    validate_source()
