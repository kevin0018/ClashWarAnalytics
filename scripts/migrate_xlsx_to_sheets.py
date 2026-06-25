import argparse
import os
import sys

import pandas as pd

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.config import Config
from src.report.sheets import GoogleSheetsReporter
from src.report.table import table_from_dataframe
from src.upload_drive import download_file


def migrate_xlsx_to_sheets(xlsx_path: str, download_from_drive: bool = False):
    if download_from_drive:
        download_file(xlsx_path)

    if not os.path.exists(xlsx_path):
        raise FileNotFoundError(f"No existe el archivo XLSX: {xlsx_path}")

    all_sheets = pd.read_excel(xlsx_path, sheet_name=None)
    reporter = GoogleSheetsReporter()

    imported = []
    for sheet_name, df in all_sheets.items():
        headers, rows = table_from_dataframe(df)
        imported_name = reporter.import_table(sheet_name, headers, rows)
        imported.append(imported_name)

    print(f"[MIGRATION] Imported {len(imported)} sheets into Google Sheets.")
    for name in imported:
        print(f" - {name}")


def main():
    parser = argparse.ArgumentParser(description="Migrates the existing CWL XLSX history into native Google Sheets tabs.")
    parser.add_argument("--xlsx", default=Config.EXCEL_FILENAME, help="Path to the local XLSX history file.")
    parser.add_argument("--download-from-drive", action="store_true", help="Download GOOGLE_DRIVE_FILE_ID before importing.")
    args = parser.parse_args()
    migrate_xlsx_to_sheets(args.xlsx, download_from_drive=args.download_from_drive)


if __name__ == "__main__":
    main()
