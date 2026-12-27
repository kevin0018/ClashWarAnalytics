"""Aggregate only rounds a player actually entered, even after a roster change."""


def summarize(clan, wars, size):
    players = {}
    rounds = []
    for index, war in enumerate(wars):
        rounds.append({key: war[key] for key in ("war_tag", "event", "round_number", "opponent")})
        for tag, entry in war["players"].items():
            player = players.setdefault(tag, {
                "tag": tag, "current": tag in clan["roster"], "cells": [None] * len(wars),
                "attacks": 0, "missed": 0, "stars": 0, "destruction": 0, "conceded": 0,
            })
            player["name"] = clan["roster"].get(tag, entry["name"])
            missed = max(0, entry["opportunities"] - entry["attacks"])
            player["cells"][index] = {
                "stars": entry["stars"], "missed": missed, "attacks": entry["attacks"],
            }
            player["missed"] += missed
            for key in ("attacks", "stars", "destruction", "conceded"):
                player[key] += entry[key]

    for player in players.values():
        used = player["attacks"]
        player["score"] = player["stars"] / max(1, used + player["missed"])
        player["destruction"] = player["destruction"] / used if used else None
        player["eligible"] = player["current"] and used > 0

    ranked = sorted(players.values(), key=lambda p: (
        not p["eligible"], -p["score"], -p["attacks"], -(p["destruction"] or 0), p["tag"],
    ))
    for rank, player in enumerate(ranked, 1):
        player["selected"] = player["eligible"] and rank <= size
    return {"rounds": rounds, "players": ranked}
