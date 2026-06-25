import os
import unittest
from unittest.mock import Mock

os.environ.setdefault("COC_API_TOKEN", "token")
os.environ.setdefault("CLAN_TAGS", "#AAA")
os.environ.setdefault("GOOGLE_SPREADSHEET_ID", "sheet")

from src.report.sheets import GoogleSheetsReporter


class SheetsReporterTests(unittest.TestCase):
    def test_write_table_clears_only_target_tab(self):
        reporter = GoogleSheetsReporter.__new__(GoogleSheetsReporter)
        reporter.spreadsheet_id = "spreadsheet"
        reporter.service = Mock()

        spreadsheets = reporter.service.spreadsheets.return_value
        values = spreadsheets.values.return_value
        values.clear.return_value.execute.return_value = {}
        values.update.return_value.execute.return_value = {}
        spreadsheets.batchUpdate.return_value.execute.return_value = {}
        spreadsheets.get.return_value.execute.return_value = {
            "sheets": [{"properties": {"sheetId": 10}, "conditionalFormats": []}]
        }

        reporter._write_table("CWL 2026-06-20", 10, ["Jugador", "Balance Neto"], [["Kevin", 3]])

        values.clear.assert_called_once()
        self.assertEqual(values.clear.call_args.kwargs["range"], "'CWL 2026-06-20'!A:ZZ")
        values.update.assert_called_once()
        self.assertEqual(values.update.call_args.kwargs["range"], "'CWL 2026-06-20'!A1")

    def test_get_or_create_sheet_reuses_existing_sheet(self):
        reporter = GoogleSheetsReporter.__new__(GoogleSheetsReporter)
        reporter._get_sheet = Mock(return_value={"properties": {"sheetId": 42}})
        sheet_id = reporter._get_or_create_sheet("Existing")
        self.assertEqual(sheet_id, 42)


if __name__ == "__main__":
    unittest.main()
