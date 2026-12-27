import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from fastapi.testclient import TestClient

from dashboard import create_app
from src.history import save_event


def snapshot(path, date, tag, attacks, clan="#A"):
    roster = [{"tag": player, "name": "Twin"} for player in ("#1", "#2", "#3")]
    members = [
        {"tag": player, "name": "Twin", "attacks": [
            {"stars": stars, "destructionPercentage": 100 if stars == 3 else 61} for stars in values
        ]}
        for player, values in attacks.items()
    ]
    war = {"warTag": tag, "state": "warEnded", "clan": {"tag": clan, "members": members},
           "opponent": {"tag": "#X"}}
    save_event(path, clan, "Clan", roster, date[:7], date, [war])


class DashboardTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.path = Path(directory.name) / "history.sqlite3"
        self.client = TestClient(create_app(self.path), base_url="http://127.0.0.1")
        self.addCleanup(self.client.close)

    def test_empty_missing_and_invalid_database(self):
        self.assertEqual(self.client.get("/api/history").json()["clans"], [])
        self.assertFalse(self.path.exists())
        self.path.write_bytes(b"invalid data")
        response = self.client.get("/api/history")
        self.assertEqual(response.status_code, 503)
        self.assertNotIn(str(self.path), response.text)

    def test_viewer_link_is_separate_from_private_etl_configuration(self):
        with patch.dict(os.environ, {"GOOGLE_SPREADSHEET_ID": "private", "CWL_PUBLIC_SHEET_URL": ""}):
            with TestClient(create_app(self.path), base_url="http://127.0.0.1") as client:
                self.assertIsNone(client.get("/api/history").json()["public_sheet_url"])

        for suffix in ("example-123/htmlview", "e/example_123/pubhtml"):
            url = "https://docs.google.com/spreadsheets/d/" + suffix
            with patch.dict(os.environ, {"CWL_PUBLIC_SHEET_URL": url}):
                with TestClient(create_app(self.path), base_url="http://127.0.0.1") as client:
                    self.assertEqual(client.get("/api/history").json()["public_sheet_url"], url)
                    snapshot(self.path, "2026-06-03", "#W1", {"#1": [3]})
                    self.assertEqual(client.get("/api/history").json()["public_sheet_url"], url)

    def test_viewer_rejects_edit_links_foreign_hosts_and_parameters(self):
        for url in (
            "https://docs.google.com/spreadsheets/d/example/edit",
            "https://example.org/spreadsheets/d/example/htmlview",
            "https://docs.google.com/spreadsheets/d/example/htmlview?key=private",
            "https://docs.google.com/spreadsheets/d/example/htmlview#private",
        ):
            with self.subTest(url=url), patch.dict(os.environ, {"CWL_PUBLIC_SHEET_URL": url}):
                with self.assertRaisesRegex(ValueError, "CWL_PUBLIC_SHEET_URL"):
                    create_app(self.path)

    def test_local_read_only(self):
        for headers in ({"Host": "example.org"}, {"Origin": "https://example.org"},
                        {"Sec-Fetch-Site": "cross-site"}):
            self.assertIn(self.client.get("/api/history", headers=headers).status_code, (400, 403))
        self.assertEqual(self.client.post("/api/history").status_code, 405)
        self.assertEqual(self.client.get("/api/history").headers["cache-control"], "no-store")
        self.assertEqual(self.client.get("/api/history?size=0").status_code, 422)
        self.assertEqual(self.client.get("/api/history?size=31").status_code, 422)

    def test_lineup_and_filters(self):
        snapshot(self.path, "2026-06-03", "#W1", {"#1": [3], "#2": [2], "#3": [], "#4": [3]})
        snapshot(self.path, "2026-06-20", "#W2", {"#1": [], "#2": [2], "#3": [0]})
        snapshot(self.path, "2026-07-01", "#W3", {"#2": [1]})
        snapshot(self.path, "2026-06-03", "#W1", {"#1": [0]}, "#B")
        data = self.client.get("/api/history?season=2026-06&size=1").json()
        self.assertEqual(len(data["clans"]), 2)
        self.assertEqual(len(data["events"]), 2)
        self.assertEqual(len(data["rounds"]), 2)
        best, second, third, departed = data["players"]
        self.assertTrue(best["selected"])
        self.assertEqual(best["tag"], "#2")
        self.assertEqual(second["score"], 1.5)
        self.assertEqual(second["missed"], 1)
        self.assertFalse(second["selected"])
        self.assertEqual(third["cells"][1]["missed"], 0)
        self.assertFalse(departed["eligible"])
        self.assertIsNone(departed["cells"][1])
        single = self.client.get("/api/history?event=2026-06-03").json()
        self.assertEqual(single["players"][0]["tag"], "#1")
        self.assertEqual(sum(p["selected"] for p in single["players"]), 2)
        other = self.client.get("/api/history", params={"clan": "#B"}).json()
        self.assertEqual(other["players"][0]["stars"], 0)
        self.assertEqual(self.client.get("/api/history?season=missing").status_code, 404)

    def test_equal_scores_prefer_more_attacks_then_tag(self):
        snapshot(self.path, "2026-06-03", "#W1", {"#3": [2], "#2": [2], "#1": [2]})
        snapshot(self.path, "2026-06-20", "#W2", {"#3": [2]})
        rows = self.client.get("/api/history?size=2").json()["players"]
        self.assertEqual([p["tag"] for p in rows], ["#3", "#1", "#2"])
        self.assertEqual([p["selected"] for p in rows], [True, True, False])

    def test_full_precision_and_distinct_attack_defense_counts(self):
        def event(offense, defense, active=False):
            wars = []
            for index, stars in enumerate(offense):
                member = {"tag": "#1", "townhallLevel": 16, "attacks": []}
                if stars is not None:
                    member["attacks"].append({"stars": stars, "destructionPercentage": 100 if stars == 3 else 64})
                incoming = []
                if index < len(defense):
                    incoming.append({"defenderTag": "#1", "stars": defense[index], "destructionPercentage": 82})
                wars.append({"warTag": f"#W{index}", "state": "inWar" if active and index == 6 else "warEnded",
                             "clan": {"tag": "#A", "members": [member]},
                             "opponent": {"tag": "#B", "members": [{"attacks": incoming}]}})
            save_event(self.path, "#A", "Alpha", [], "2026-06", "2026-06-03", wars)
            return self.client.get("/api/history").json()

        data = event([3, 3, 3, 3, 3, 3, 2], [2] * 7)
        for row in (data["players"][0], data["totals"]):
            self.assertEqual(row["avg_total"], 6 / 7)
            self.assertEqual(row["net_balance"], 6)
            self.assertEqual(row["destruction"], 664 / 7)
            self.assertEqual(row["damage_received"], 82)
            self.assertEqual(row["triples"], 6)
        self.assertEqual(data["players"][0]["town_hall"], 16)

        row = event([3, 2, 1, 0, 1, None, None], [2, 2, 1], True)["players"][0]
        self.assertEqual((row["attacks"], row["defenses"]), (5, 3))
        self.assertEqual([row[k] for k in ("triples", "doubles", "singles", "zeros")], [1, 1, 2, 1])
        self.assertEqual(row["avg_total"], -4 / 15)
        self.assertEqual(row["net_balance"], 2)
        self.assertEqual((row["missed"], row["pending"]), (1, 1))
        row = event([None] * 7, [3])["players"][0]
        self.assertIsNone(row["avg_attack"])
        self.assertIsNone(row["avg_total"])
        self.assertEqual(row["net_balance"], -3)
        self.assertEqual(row["pending"], 0)

    def test_undefended_has_no_artificial_advantage(self):
        snapshot(self.path, "2026-06-03", "#W1", {"#1": [3]})
        snapshot(self.path, "2026-06-20", "#W2", {"#1": [2]})
        data = self.client.get("/api/history?latest=true").json()
        self.assertEqual(len(data["rounds"]), 1)
        for row in (data["totals"], data["players"][0]):
            self.assertEqual(row["stars"], 2)
            for key in ("avg_total", "avg_defense", "damage_received", "net_balance"):
                self.assertIsNone(row[key])

    def test_clan_uses_weighted_averages_and_rounds_only_at_display(self):
        wars = []
        for i in range(3):
            members = [{"tag": "#1", "attacks": [{"stars": 1 if i else 2, "destructionPercentage": 65}]}]
            if i == 0:
                members.append({"tag": "#2", "attacks": [{"stars": 3, "destructionPercentage": 100}]})
            attacks = [{"defenderTag": "#1", "stars": 1 if i == 0 else 2, "destructionPercentage": 70}]
            wars.append({"warTag": f"#W{i}", "state": "warEnded", "clan": {"tag": "#A", "members": members},
                         "opponent": {"tag": "#B", "members": [{"attacks": attacks}]}})
        save_event(self.path, "#A", "Alpha", [], "2026-06", "2026-06-03", wars)
        data = self.client.get("/api/history").json()
        player = next(p for p in data["players"] if p["tag"] == "#1")
        self.assertEqual(player["avg_total"], -1 / 3)
        self.assertEqual(player["net_balance"], -1)
        self.assertEqual(data["totals"]["avg_attack"], 7 / 4)
        self.assertEqual(data["totals"]["avg_total"], 1 / 12)
