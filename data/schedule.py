"""Match calendar for the 2026 FIFA World Cup."""

from datetime import date

# ── Group Stage Matchdays ──────────────────────────────────────────────────
# Each matchday maps to (start_date, end_date)
GROUP_MATCHDAYS: dict[int, tuple[date, date]] = {
    1: (date(2026, 6, 11), date(2026, 6, 17)),
    2: (date(2026, 6, 18), date(2026, 6, 23)),
    3: (date(2026, 6, 24), date(2026, 6, 27)),
}

# ── Knockout Stage Dates ───────────────────────────────────────────────────
# Each round maps to (start_date, end_date) with optional venue
KNOCKOUT_DATES: dict[str, dict] = {
    "Round of 32": {
        "start": date(2026, 6, 28),
        "end": date(2026, 7, 3),
    },
    "Round of 16": {
        "start": date(2026, 7, 4),
        "end": date(2026, 7, 7),
    },
    "Quarterfinals": {
        "start": date(2026, 7, 9),
        "end": date(2026, 7, 11),
    },
    "Semifinals": {
        "start": date(2026, 7, 14),
        "end": date(2026, 7, 15),
    },
    "Third Place": {
        "start": date(2026, 7, 18),
        "end": date(2026, 7, 18),
        "venue": "Hard Rock Stadium, Miami",
    },
    "Final": {
        "start": date(2026, 7, 19),
        "end": date(2026, 7, 19),
        "venue": "MetLife Stadium, East Rutherford, NJ",
    },
}

# ── Match Number Ranges ────────────────────────────────────────────────────
# Maps match number ranges to round names
MATCH_NUMBERS: dict[str, tuple[int, int]] = {
    "Group Stage": (1, 72),
    "Round of 32": (73, 88),
    "Round of 16": (89, 96),
    "Quarterfinals": (97, 100),
    "Semifinals": (101, 102),
    "Third Place": (103, 103),
    "Final": (104, 104),
}

# ── Key Match Venues ───────────────────────────────────────────────────────
VENUES: dict[str, str] = {
    "Final": "MetLife Stadium, East Rutherford, NJ",
    "Third Place": "Hard Rock Stadium, Miami",
}
