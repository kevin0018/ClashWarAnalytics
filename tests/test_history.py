import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("COC_API_TOKEN", "test-token")
os.environ.setdefault("CLAN_TAGS", "#A")

import main
from bot import TelegramBotRunner
from src.config import Config
from src.history import read_history, save_event
from src.pipeline import run_pipeline


def war():
    return {
        "state": "warEnded", "preparationStartTime": "20260603T080000.000Z",
        "clan": {"tag": "#B", "members": [
            {"tag": "#P3", "attacks": [{"defenderTag": "#P1", "stars": 2, "destructionPercentage": 87}]}
        ]},
        "opponent": {"tag": "#A", "members": [
            {"tag": "#P1", "name": "Twin", "attacks": [
                {"defenderTag": "#P3", "stars": 3, "destructionPercentage": 100}
            ]},
            {"tag": "#P2", "name": "Twin"},
        ]},
    }


class HistoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "history.sqlite3"
        self.enter_patch(patch.multiple(Config, CLAN_TAGS=["#A"], HISTORY_DB=str(self.path),
                                        TELEGRAM_CHAT_ID="123", TELEGRAM_BOT_TOKEN="fake",
                                        RUNTIME_STATUS_FILE=str(self.path.with_suffix(".json"))))
        self.enter_patch(patch("src.pipeline.time.sleep"))
        self.client = self.enter_patch(patch("src.pipeline.CoCClient")).return_value
        self.reporter = self.enter_patch(patch("src.pipeline.GoogleSheetsReporter")).return_value
        self.client.get_clan_info.return_value = {
            "name": "Alpha", "memberList": [{"tag": "#P1", "name": "Renamed"}, {"tag": "#P4", "name": "Bench"}],
        }
        self.group = {"season": "2026-06", "rounds": [{"warTags": ["#0", "#W1"]}]}
        self.client.get_league_group.return_value = self.group
        self.client.get_league_war.return_value = war()

    def enter_patch(self, mock):
        self.addCleanup(mock.stop)
        return mock.start()

    @patch("main.send_telegram_message")
    @patch("bot.send_telegram_message")
    def test_cli_and_bot_refresh_the_same_war(self, send_bot, send_cli):
        self.assertEqual(main.main(), 0)
        send_cli.assert_called_once()
        data = read_history(self.path)[0]
        self.assertEqual(data["roster"], {"#P1": "Renamed", "#P4": "Bench"})
        first = data["wars"][0]
        self.assertEqual(first["war_tag"], "#W1")
        self.assertEqual(set(first["players"]), {"#P1", "#P2"})
        self.assertEqual(first["players"]["#P1"]["conceded"], 2)
        self.assertEqual(first["players"]["#P2"]["attacks"], 0)

        self.client.get_league_war.return_value["opponent"]["members"] = [{"tag": "#P1"}]
        runner = TelegramBotRunner()
        runner.pipeline_lock.acquire()
        runner._run_pipeline_thread()
        send_bot.assert_called_once()
        self.assertEqual(self.reporter.generate.call_count, 2)
        wars = read_history(self.path)[0]["wars"]
        self.assertEqual(len(wars), 1)
        self.assertEqual(list(wars[0]["players"]), ["#P1"])
        self.assertEqual(wars[0]["players"]["#P1"]["stars"], 0)

    def test_multiple_events_and_clans_share_no_player_totals(self):
        run_pipeline()
        self.group["rounds"][0]["warTags"] = ["#W2"]
        self.client.get_league_war.return_value["preparationStartTime"] = "20260620T080000.000Z"
        run_pipeline()
        save_event(self.path, "#B", "Beta", [], "2026-06", "2026-06-03", [dict(war(), warTag="#W1")])
        first, second = read_history(self.path)
        self.assertEqual([w["event"] for w in first["wars"]], ["2026-06-03", "2026-06-20"])
        self.assertEqual(second["wars"][0]["players"]["#P3"]["stars"], 2)

    def test_partial_league_updates_dashboard_but_skips_sheets(self):
        self.group["rounds"].append({"warTags": ["#W1"]})
        self.assertTrue(run_pipeline().skipped)
        self.group["rounds"].pop()
        self.client.get_league_war.return_value["state"] = "inWar"
        self.assertTrue(run_pipeline().skipped)
        wars = read_history(self.path)[0]["wars"]
        self.assertEqual(len(wars), 1)
        self.assertEqual(wars[0]["state"], "inWar")
        self.reporter.generate.assert_not_called()
        self.client.get_league_war.return_value["state"] = "warEnded"
        self.assertTrue(run_pipeline().generated)
        self.assertEqual([w["state"] for w in read_history(self.path)[0]["wars"]], ["warEnded"])
        self.reporter.generate.assert_called_once()

    def test_storage_errors_and_opt_out_preserve_sheets(self):
        for path in ("", str(self.path.parent)):
            with patch.object(Config, "HISTORY_DB", path):
                self.assertTrue(run_pipeline().generated)
        self.assertEqual(self.reporter.generate.call_count, 2)
        self.assertFalse(self.path.exists())

    def test_partial_refresh_rolls_back(self):
        run_pipeline()
        before = read_history(self.path)
        malformed = dict(war(), warTag="#W1")
        del malformed["opponent"]["members"][1]["tag"]
        with self.assertRaises(KeyError):
            save_event(self.path, "#A", "Alpha", [], "2026-06", "2026-06-03", [malformed])
        self.assertEqual(read_history(self.path), before)
