"""Local snapshots of completed CWL events, independent of Sheets and credentials."""

import sqlite3
from contextlib import closing
from pathlib import Path


DEFAULT_DATABASE = "runtime/history.sqlite3"

SCHEMA = """
CREATE TABLE IF NOT EXISTS roster (
    clan_tag TEXT NOT NULL, player_tag TEXT NOT NULL, name TEXT NOT NULL,
    PRIMARY KEY (clan_tag, player_tag)
);
CREATE TABLE IF NOT EXISTS wars (
    clan_tag TEXT NOT NULL, war_tag TEXT NOT NULL, clan_name TEXT NOT NULL,
    season TEXT NOT NULL, event TEXT NOT NULL, round_number INTEGER NOT NULL,
    opponent TEXT NOT NULL,
    PRIMARY KEY (clan_tag, war_tag)
);
CREATE TABLE IF NOT EXISTS performances (
    clan_tag TEXT NOT NULL, war_tag TEXT NOT NULL, player_tag TEXT NOT NULL,
    name TEXT NOT NULL, opportunities INTEGER NOT NULL, attacks INTEGER NOT NULL,
    stars INTEGER NOT NULL, destruction REAL NOT NULL, conceded INTEGER NOT NULL,
    PRIMARY KEY (clan_tag, war_tag, player_tag),
    FOREIGN KEY (clan_tag, war_tag) REFERENCES wars ON DELETE CASCADE
);
"""


def save_event(path, clan_tag, clan_name, roster, season, label, wars):
    """Replace each war atomically, including corrections and departed players."""
    if not wars or any(war["state"] != "warEnded" for war in wars):
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        db.execute("DELETE FROM roster WHERE clan_tag = ?", (clan_tag,))
        db.executemany(
            "INSERT OR REPLACE INTO roster VALUES (?, ?, ?)",
            [(clan_tag, member["tag"], member.get("name") or member["tag"]) for member in roster],
        )
        for number, war in enumerate(wars, 1):
            ours, enemy = war["clan"], war["opponent"]
            if ours["tag"] != clan_tag:
                ours, enemy = enemy, ours
            if ours["tag"] != clan_tag:
                raise ValueError("Unrelated war")
            key = (clan_tag, war["warTag"])
            db.execute(
                "INSERT OR REPLACE INTO wars VALUES (?, ?, ?, ?, ?, ?, ?)",
                (*key, clan_name, season or label[:7], label, number, enemy.get("name") or enemy["tag"]),
            )
            conceded = {}
            for attacker in enemy.get("members", []):
                for attack in attacker.get("attacks", []):
                    tag = attack["defenderTag"]
                    conceded[tag] = conceded.get(tag, 0) + attack["stars"]

            for member in ours["members"]:
                tag = member["tag"]
                attacks = member.get("attacks", [])
                db.execute(
                    "INSERT OR REPLACE INTO performances VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        *key, tag, member.get("name") or tag, war.get("attacksPerMember") or 1,
                        len(attacks), sum(a["stars"] for a in attacks),
                        sum(a["destructionPercentage"] for a in attacks), conceded.get(tag, 0),
                    ),
                )


def read_history(path):
    """Read one consistent snapshot without creating or changing the database."""
    with closing(sqlite3.connect(Path(path).resolve().as_uri() + "?mode=ro", uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        wars = db.execute("SELECT * FROM wars ORDER BY clan_tag, event, round_number, war_tag")
        clans = {}
        by_war = {}
        for row in wars:
            war = dict(row)
            tag = war["clan_tag"]
            clan = clans.setdefault(tag, {"tag": tag, "wars": [], "roster": {}})
            clan["name"] = war["clan_name"]
            clan["wars"].append(war)
            war["players"] = {}
            by_war[tag, war["war_tag"]] = war
        for row in db.execute("SELECT * FROM performances"):
            war = by_war[row["clan_tag"], row["war_tag"]]
            war["players"][row["player_tag"]] = dict(row)
        for tag, player, name in db.execute("SELECT * FROM roster"):
            clans[tag]["roster"][player] = name
        return list(clans.values())
