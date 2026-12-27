"""Populate a separate local dashboard database using invented CWL events."""

from pathlib import Path

from src.history import save_event


def generate(path):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.touch(exist_ok=False)
    names = "Argos Nébula Orion Vega Selene Norte Lince Prisma Aura Leo Atlas Quasar Cobalto Zeta Rayo Sirio Luna Lyra Centella"
    roster = [{"tag": f"#A{i:03}", "name": name, "townHallLevel": 17 - i % 4} for i, name in enumerate(names.split())]
    for clan, name in (("#NORTH", "Guardia Norte"), ("#SOUTH", "Faro Sur")):
        for date in ("2026-06-03", "2026-06-20", "2026-07-01"):
            wars = []
            for number in range(7):
                members = []
                for i, player in enumerate(roster):
                    if (i + number * 3) % 19 < 4:
                        continue
                    value = (i * 5 + number * 7 + int(date[-2:]) + len(name)) % 11
                    stars = 3 if value >= 6 else min(value, 2)
                    attack = {"stars": stars, "destructionPercentage": 100 if stars == 3 else 40 + stars * 18}
                    members.append({**player, "attacks": [] if (i + number) % 12 == 0 else [attack]})
                defenses = []
                for i, member in enumerate(members):
                    conceded = (i + number) % 4
                    defenses.append({"attacks": [{
                        "defenderTag": member["tag"], "stars": conceded,
                        "destructionPercentage": 100 if conceded == 3 else 37 + 22 * conceded,
                    }]})
                active = date == "2026-07-01" and number == 6
                wars.append({
                    "warTag": f"{clan}-{date}-{number}", "state": "inWar" if active else "warEnded",
                    "clan": {"tag": clan, "members": members},
                    "opponent": {"tag": "#B", "name": "Viento", "members": defenses},
                })
            save_event(path, clan, name, roster, date[:7], date, wars)


if __name__ == "__main__":
    destination = Path("runtime/demo.sqlite3")
    try:
        generate(destination)
    except FileExistsError:
        raise SystemExit(f"{destination} already exists. Use it with --database.") from None
    print(f"python dashboard.py --database {destination}")
