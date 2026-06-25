import os
import unittest
from unittest.mock import patch

os.environ.setdefault("COC_API_TOKEN", "token")
os.environ.setdefault("CLAN_TAGS", "#AAA")
os.environ.setdefault("GOOGLE_SPREADSHEET_ID", "sheet")

from src.pipeline import build_report_label, process_league_rounds
from src.report.table import safe_sheet_name


class FakeClient:
    def __init__(self, wars):
        self.wars = wars

    def get_league_war(self, tag):
        return self.wars[tag]


class FakeAnalyzer:
    def __init__(self):
        self.processed = []

    def process_round(self, war_data, clan_tag):
        self.processed.append((war_data, clan_tag))


class PipelineTests(unittest.TestCase):
    def test_sheet_name_distinguishes_two_cwls_same_month(self):
        first = safe_sheet_name("MainClan", "2026-06-03")
        second = safe_sheet_name("MainClan", "2026-06-20")
        self.assertNotEqual(first, second)
        self.assertEqual(first, "MainClan 2026-06-03")

    def test_report_label_uses_first_war_time(self):
        label = build_report_label(
            {},
            [
                {"preparationStartTime": "20260620T080000.000Z"},
                {"preparationStartTime": "20260621T080000.000Z"},
            ],
        )
        self.assertEqual(label, "2026-06-20")

    def test_process_league_rounds_requires_finished_rounds(self):
        league_group = {"rounds": [{"warTags": ["#WAR1"]}, {"warTags": ["#WAR2"]}]}
        wars = {
            "#WAR1": {"state": "warEnded", "clan": {"tag": "#AAA"}, "opponent": {"tag": "#BBB"}},
            "#WAR2": {"state": "inWar", "clan": {"tag": "#AAA"}, "opponent": {"tag": "#CCC"}},
        }
        analyzer = FakeAnalyzer()
        with patch("src.pipeline.time.sleep"):
            processed, incomplete, missing = process_league_rounds(FakeClient(wars), analyzer, league_group, "#AAA")
        self.assertEqual(len(processed), 2)
        self.assertEqual(incomplete, ["R2: inWar"])
        self.assertEqual(missing, [])
        self.assertEqual(len(analyzer.processed), 2)


if __name__ == "__main__":
    unittest.main()
