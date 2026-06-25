from typing import List, Optional

from google.oauth2 import service_account
from googleapiclient.discovery import build

from src.config import Config
from src.report.table import DECIMAL_HEADERS, PERCENT_HEADERS, column_index, player_stats_to_table, safe_sheet_name, safe_title


SCOPES = ["https://www.googleapis.com/auth/spreadsheets"]


class GoogleSheetsReporter:
    """Writes CWL reports into one tab of a native Google Sheet."""

    def __init__(self, spreadsheet_id: Optional[str] = None, service_account_file: Optional[str] = None):
        self.spreadsheet_id = spreadsheet_id or Config.GOOGLE_SPREADSHEET_ID
        self.service_account_file = service_account_file or Config.SERVICE_ACCOUNT_FILE

        if not self.spreadsheet_id:
            raise ValueError("GOOGLE_SPREADSHEET_ID no esta configurado en .env")

        creds = service_account.Credentials.from_service_account_file(self.service_account_file, scopes=SCOPES)
        self.service = build("sheets", "v4", credentials=creds)

    def generate(self, data: list, clan_name: str, report_label: str) -> str:
        headers, rows = player_stats_to_table(data)
        if not rows:
            print(f"[WARN] No active data for clan: {clan_name}.")
            return ""

        sheet_name = safe_sheet_name(clan_name, report_label)
        sheet_id = self._get_or_create_sheet(sheet_name)
        self._write_table(sheet_name, sheet_id, headers, rows)
        print(f"[SHEETS] Report updated successfully: {sheet_name}")
        return sheet_name

    def import_table(self, sheet_name: str, headers: List[str], rows: List[List[object]]) -> str:
        safe_name = safe_title(sheet_name)
        sheet_id = self._get_or_create_sheet(safe_name)
        self._write_table(safe_name, sheet_id, headers, rows)
        print(f"[SHEETS] Imported sheet: {safe_name}")
        return safe_name

    def _get_or_create_sheet(self, title: str) -> int:
        existing = self._get_sheet(title)
        if existing:
            return existing["properties"]["sheetId"]

        response = self.service.spreadsheets().batchUpdate(
            spreadsheetId=self.spreadsheet_id,
            body={
                "requests": [
                    {
                        "addSheet": {
                            "properties": {
                                "title": title,
                                "gridProperties": {"frozenRowCount": 1},
                            }
                        }
                    }
                ]
            },
        ).execute()
        return response["replies"][0]["addSheet"]["properties"]["sheetId"]

    def _get_sheet(self, title: str):
        metadata = self.service.spreadsheets().get(
            spreadsheetId=self.spreadsheet_id,
            fields="sheets(properties(sheetId,title))",
        ).execute()

        for sheet in metadata.get("sheets", []):
            if sheet.get("properties", {}).get("title") == title:
                return sheet
        return None

    def _write_table(self, sheet_name: str, sheet_id: int, headers: List[str], rows: List[List[object]]):
        if not headers:
            print(f"[WARN] Sheet '{sheet_name}' has no headers. Skipping write.")
            return

        values = [headers] + rows
        row_count = len(values)
        col_count = len(headers)

        self.service.spreadsheets().values().clear(
            spreadsheetId=self.spreadsheet_id,
            range=f"'{sheet_name}'!A:ZZ",
            body={},
        ).execute()

        self.service.spreadsheets().values().update(
            spreadsheetId=self.spreadsheet_id,
            range=f"'{sheet_name}'!A1",
            valueInputOption="USER_ENTERED",
            body={"values": values},
        ).execute()

        self._apply_formatting(sheet_id, headers, row_count, col_count)

    def _apply_formatting(self, sheet_id: int, headers: List[str], row_count: int, col_count: int):
        requests = self._delete_conditional_format_requests(sheet_id)
        requests.extend(
            [
                {
                    "updateSheetProperties": {
                        "properties": {
                            "sheetId": sheet_id,
                            "gridProperties": {"frozenRowCount": 1},
                        },
                        "fields": "gridProperties.frozenRowCount",
                    }
                },
                {
                    "repeatCell": {
                        "range": {
                            "sheetId": sheet_id,
                            "startRowIndex": 0,
                            "endRowIndex": 1,
                            "startColumnIndex": 0,
                            "endColumnIndex": col_count,
                        },
                        "cell": {
                            "userEnteredFormat": {
                                "backgroundColor": {"red": 0.208, "green": 0.408, "blue": 0.329},
                                "horizontalAlignment": "CENTER",
                                "verticalAlignment": "MIDDLE",
                                "textFormat": {"bold": True, "foregroundColor": {"red": 1, "green": 1, "blue": 1}},
                            }
                        },
                        "fields": "userEnteredFormat(backgroundColor,horizontalAlignment,verticalAlignment,textFormat)",
                    }
                },
                {
                    "setBasicFilter": {
                        "filter": {
                            "range": {
                                "sheetId": sheet_id,
                                "startRowIndex": 0,
                                "endRowIndex": row_count,
                                "startColumnIndex": 0,
                                "endColumnIndex": col_count,
                            }
                        }
                    }
                },
                {
                    "autoResizeDimensions": {
                        "dimensions": {
                            "sheetId": sheet_id,
                            "dimension": "COLUMNS",
                            "startIndex": 0,
                            "endIndex": col_count,
                        }
                    }
                },
            ]
        )

        for header in PERCENT_HEADERS:
            idx = column_index(headers, header)
            if idx is not None:
                requests.append(self._number_format_request(sheet_id, idx, row_count, "PERCENT", "0.00%"))

        for header in DECIMAL_HEADERS:
            idx = column_index(headers, header)
            if idx is not None:
                requests.append(self._number_format_request(sheet_id, idx, row_count, "NUMBER", "0.00"))

        net_idx = column_index(headers, "Balance Neto")
        if net_idx is not None and row_count > 1:
            requests.append(
                {
                    "addConditionalFormatRule": {
                        "rule": {
                            "ranges": [
                                {
                                    "sheetId": sheet_id,
                                    "startRowIndex": 1,
                                    "endRowIndex": row_count,
                                    "startColumnIndex": net_idx,
                                    "endColumnIndex": net_idx + 1,
                                }
                            ],
                            "gradientRule": {
                                "minpoint": {"color": {"red": 0.973, "green": 0.412, "blue": 0.420}, "type": "MIN"},
                                "midpoint": {"color": {"red": 1, "green": 1, "blue": 1}, "type": "PERCENTILE", "value": "50"},
                                "maxpoint": {"color": {"red": 0.388, "green": 0.745, "blue": 0.482}, "type": "MAX"},
                            },
                        },
                        "index": 0,
                    }
                }
            )

        self.service.spreadsheets().batchUpdate(
            spreadsheetId=self.spreadsheet_id,
            body={"requests": requests},
        ).execute()

    def _delete_conditional_format_requests(self, sheet_id: int) -> List[dict]:
        metadata = self.service.spreadsheets().get(
            spreadsheetId=self.spreadsheet_id,
            fields="sheets(properties(sheetId),conditionalFormats)",
        ).execute()

        rules_count = 0
        for sheet in metadata.get("sheets", []):
            if sheet.get("properties", {}).get("sheetId") == sheet_id:
                rules_count = len(sheet.get("conditionalFormats", []))
                break

        return [
            {
                "deleteConditionalFormatRule": {
                    "sheetId": sheet_id,
                    "index": index,
                }
            }
            for index in reversed(range(rules_count))
        ]

    @staticmethod
    def _number_format_request(sheet_id: int, column: int, row_count: int, number_type: str, pattern: str):
        return {
            "repeatCell": {
                "range": {
                    "sheetId": sheet_id,
                    "startRowIndex": 1,
                    "endRowIndex": row_count,
                    "startColumnIndex": column,
                    "endColumnIndex": column + 1,
                },
                "cell": {"userEnteredFormat": {"numberFormat": {"type": number_type, "pattern": pattern}}},
                "fields": "userEnteredFormat.numberFormat",
            }
        }
