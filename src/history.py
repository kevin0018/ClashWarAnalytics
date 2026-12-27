"""Local snapshots of CWL rounds, independent of Sheets and credentials."""

import sqlite3
from collections import Counter, defaultdict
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
    opponent TEXT NOT NULL, state TEXT NOT NULL DEFAULT 'warEnded',
    PRIMARY KEY (clan_tag, war_tag)
);
CREATE TABLE IF NOT EXISTS performances (
    clan_tag TEXT NOT NULL, war_tag TEXT NOT NULL, player_tag TEXT NOT NULL,
    name TEXT NOT NULL, opportunities INTEGER NOT NULL, attacks INTEGER NOT NULL,
    stars INTEGER NOT NULL, destruction REAL NOT NULL, conceded INTEGER NOT NULL,
    PRIMARY KEY (clan_tag, war_tag, player_tag),
    FOREIGN KEY (clan_tag, war_tag) REFERENCES wars ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS round_details (
    clan_tag TEXT NOT NULL, war_tag TEXT NOT NULL, player_tag TEXT NOT NULL,
    town_hall INTEGER, triples INTEGER NOT NULL, doubles INTEGER NOT NULL,
    singles INTEGER NOT NULL, zeros INTEGER NOT NULL,
    defenses INTEGER NOT NULL, damage_received REAL,
    PRIMARY KEY (clan_tag, war_tag, player_tag),
    FOREIGN KEY (clan_tag, war_tag, player_tag) REFERENCES performances ON DELETE CASCADE
);
"""


def save_event(path, clan_tag, clan_name, roster, season, label, wars):
    """Replace each war atomically, including corrections and departed players."""
    if not wars or any(war["state"] not in ("warEnded", "inWar") for war in wars):
        return
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path)) as db, db:
        db.execute("PRAGMA foreign_keys = ON")
        db.executescript(SCHEMA)
        # Keep databases from the first dashboard version readable and upgradable.
        db.execute("BEGIN IMMEDIATE")
        if "state" not in {row[1] for row in db.execute("PRAGMA table_info(wars)")}:
            db.execute("ALTER TABLE wars ADD COLUMN state TEXT NOT NULL DEFAULT 'warEnded'")
        levels = {m["tag"]: m.get("townHallLevel") for m in roster}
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
                "INSERT OR REPLACE INTO wars VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                (*key, clan_name, season or label[:7], label, number, enemy.get("name") or enemy["tag"], war["state"]),
            )
            incoming = defaultdict(list)
            for attacker in enemy.get("members", []):
                for attack in attacker.get("attacks", []):
                    incoming[attack["defenderTag"]].append(attack)

            for member in ours["members"]:
                tag = member["tag"]
                attacks = member.get("attacks", [])
                defenses = incoming[tag]
                stars = Counter(a["stars"] for a in attacks)
                received = [a.get("destructionPercentage") for a in defenses]
                db.execute(
                    "INSERT OR REPLACE INTO performances VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        *key, tag, member.get("name") or tag, war.get("attacksPerMember") or 1,
                        len(attacks), sum(a["stars"] for a in attacks),
                        sum(a["destructionPercentage"] for a in attacks), sum(a["stars"] for a in defenses),
                    ),
                )
                db.execute(
                    "INSERT OR REPLACE INTO round_details VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        *key, tag, member.get("townhallLevel") or member.get("townHallLevel") or levels.get(tag),
                        stars[3], stars[2], stars[1], stars[0], len(defenses),
                        sum(received) if None not in received else None,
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
        query = "SELECT * FROM performances"
        if db.execute("SELECT 1 FROM sqlite_master WHERE name='round_details'").fetchone():
            query += " LEFT JOIN round_details USING (clan_tag, war_tag, player_tag)"
        for row in db.execute(query):
            war = by_war[row["clan_tag"], row["war_tag"]]
            war["players"][row["player_tag"]] = dict(row)
        for tag, player, name in db.execute("SELECT * FROM roster"):
            clans[tag]["roster"][player] = name
        return list(clans.values())
