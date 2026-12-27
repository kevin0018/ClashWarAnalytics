import tempfile
import unittest
from pathlib import Path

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
