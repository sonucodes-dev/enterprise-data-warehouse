from openpyxl import load_workbook

from src.utils.config_loader import ROOT, load_source_config


def profile_retail():
    config = load_source_config()
    file_path = ROOT / config["file_path"]

    workbook = load_workbook(
        file_path,
        read_only=True,
        data_only=True
    )

    total_records = 0

    try:
        for sheet in workbook.worksheets:
            rows = sheet.iter_rows(values_only=True)
            headers = next(rows)

            missing = {column: 0 for column in headers}
            record_count = 0

            for row in rows:
                if all(value is None for value in row):
                    continue

                record_count += 1

                for column, value in zip(headers, row):
                    if value is None:
                        missing[column] += 1

            total_records += record_count

            print(f"\nWorksheet: {sheet.title}")
            print(f"Records: {record_count:,}")
            print("\nMissing values:")

            for column, count in missing.items():
                percentage = (
                    count / record_count * 100
                    if record_count else 0
                )
                print(f"{column}: {count:,} ({percentage:.2f}%)")

        print(f"\nTotal records: {total_records:,}")

    finally:
        workbook.close()


if __name__ == "__main__":
    profile_retail()
