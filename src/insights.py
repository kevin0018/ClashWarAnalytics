"""Aggregate CWL performance per player and clan without rounding intermediate values."""

from fractions import Fraction


TOTALS = ("attacks", "stars", "destruction", "conceded", "defenses", "damage_received",
          "triples", "doubles", "singles", "zeros", "pending", "missed", "available")


def _add(target, source):
    for key in TOTALS:
        # Legacy rows lack defense counts and star breakdowns. Do not invent zeros.
        if target[key] is None or source.get(key) is None:
            target[key] = None
        else:
            target[key] += source[key]


def _metrics(row):
    attacks, defenses = row["attacks"], row["defenses"]
    attack = Fraction(row["stars"], attacks) if attacks else None
    defense = Fraction(row["conceded"], defenses) if defenses else None
    row["avg_attack"] = float(attack) if attacks else None
    row["avg_defense"] = float(defense) if defenses else None
    row["avg_total"] = float(attack - defense) if attacks and defenses else None
    row["net_balance"] = row["stars"] - row["conceded"] if defenses else None
    row["destruction"] = row["destruction"] / attacks if attacks else None
    damage = row["damage_received"]
    row["damage_received"] = damage / defenses if defenses and damage is not None else None


def summarize(clan, wars, size):
    players = {}
    rounds = []
    totals = dict.fromkeys(TOTALS, 0)
    for index, war in enumerate(wars):
        active = war.get("state") == "inWar"
        details = {key: war[key] for key in ("war_tag", "event", "round_number", "opponent")}
        rounds.append({**details, "active": active})
        for tag, entry in war["players"].items():
            player = players.setdefault(tag, {
                "tag": tag, "current": tag in clan["roster"], "cells": [None] * len(wars),
                **dict.fromkeys(TOTALS, 0),
            })
            player["name"] = clan["roster"].get(tag, entry["name"])
            player["town_hall"] = entry.get("town_hall") or player.get("town_hall")
            unused = max(0, entry["opportunities"] - entry["attacks"])
            cell = {
                "stars": entry["stars"], "attacks": entry["attacks"],
                "pending": unused if active else 0, "missed": 0 if active else unused,
                "available": entry["attacks"] + unused,
            }
            player["cells"][index] = cell
            _add(player, {**entry, **cell})

    for player in players.values():
        _add(totals, player)
        _metrics(player)
        used = player["attacks"]
        player["score"] = player["stars"] / max(1, used + player["missed"])
        player["eligible"] = player["current"] and used > 0
    _metrics(totals)

    ranked = sorted(players.values(), key=lambda p: (
        not p["eligible"], -p["score"], -p["attacks"], -(p["destruction"] or 0), p["tag"],
    ))
    for rank, player in enumerate(ranked, 1):
        player["selected"] = player["eligible"] and rank <= size
    return {"rounds": rounds, "players": ranked, "totals": totals}
