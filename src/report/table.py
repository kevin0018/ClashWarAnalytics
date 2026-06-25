import re
from datetime import datetime
from typing import Iterable, List, Optional, Sequence, Tuple


COLUMN_ORDER = [
    ("name", "Jugador"),
    ("town_hall_level", "TH"),
    ("attacks_used", "Ataques"),
    ("three_star_count", "3 Estrellas"),
    ("two_star_count", "2 Estrellas"),
    ("one_star_count", "1 Estrella"),
    ("zero_star_count", "0 Estrellas"),
    ("stars_earned", "Estrellas Atq."),
    ("avg_destruction", "Destr %"),
    ("avg_stars_attack", "Prom. Atq"),
    ("defense_count", "Defensas"),
    ("stars_conceded", "Estrellas Def."),
    ("avg_stars_defense", "Prom. Def"),
    ("avg_destruction_defense", "% Dest. Recib."),
    ("net_balance", "Balance Neto"),
]

PERCENT_HEADERS = {"Destr %", "% Dest. Recib."}
DECIMAL_HEADERS = {"Prom. Atq", "Prom. Def"}


def safe_sheet_name(clan_name: str, report_label: Optional[str], max_length: int = 100) -> str:
    safe_clan = safe_title(clan_name, "Clan", max_length)
    safe_label = safe_title(report_label or datetime.now().strftime("%Y-%m-%d"), datetime.now().strftime("%Y-%m-%d"), max_length)
    separator = " "
    max_clan_len = max(1, max_length - len(separator) - len(safe_label))
    return f"{safe_clan[:max_clan_len].rstrip()}{separator}{safe_label}"[:max_length]


def safe_title(value: str, fallback: str = "Sheet", max_length: int = 100) -> str:
    return _safe_fragment(value, fallback)[:max_length]


def player_stats_to_table(data: Iterable[object]) -> Tuple[List[str], List[List[object]]]:
    rows = []

    for player in data:
        if getattr(player, "attacks_used", 0) <= 0 and getattr(player, "defense_count", 0) <= 0:
            continue

        row = []
        for attr, header in COLUMN_ORDER:
            value = getattr(player, attr, "")
            if header in PERCENT_HEADERS and value not in (None, ""):
                value = float(value) / 100.0
            elif value is None:
                value = ""
            row.append(value)
        rows.append(row)

    return [header for _, header in COLUMN_ORDER], rows


def table_from_dataframe(df) -> Tuple[List[str], List[List[object]]]:
    headers = [str(column) for column in df.columns]
    rows = []
    for row in df.itertuples(index=False, name=None):
        rows.append([_normalize_cell(value) for value in row])
    return headers, rows


def _normalize_cell(value):
    if value is None:
        return ""
    try:
        if value != value:
            return ""
    except Exception:
        pass
    return value


def _safe_fragment(value: str, fallback: str) -> str:
    safe = re.sub(r"[\[\]\*\?/\\:]", "", str(value or ""))
    safe = "".join(c for c in safe if c.isalnum() or c in (" ", "_", "-")).strip()
    return re.sub(r"\s+", " ", safe) or fallback


def column_index(headers: Sequence[str], header: str) -> Optional[int]:
    try:
        return list(headers).index(header)
    except ValueError:
        return None
