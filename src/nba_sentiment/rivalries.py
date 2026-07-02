"""Curated rivalry seed data (from https://basketball.fandom.com/wiki/Rivalries_of_the_NBA).

Two snapshots exist: RIVALRY_YEAR_CURRENT (the 2019 season view) and
RIVALRY_YEAR_HISTORIC (an "all-time" view the original project stored under the
year 2018). "Biggest" rivalries weigh 1.0, intra-division ones 0.5. When a pair
appears in both lists the higher weight wins.
"""

from __future__ import annotations

from .teams import team_pair

RIVALRY_YEAR_CURRENT = 2019
RIVALRY_YEAR_HISTORIC = 2018

_INTRA_EAST = {
    "Boston Celtics": ["Philadelphia 76ers", "Brooklyn Nets", "New York Knicks",
                       "Detroit Pistons", "Orlando Magic", "Chicago Bulls",
                       "Atlanta Hawks", "Miami Heat"],
    "New York Knicks": ["Philadelphia 76ers"],
    "Chicago Bulls": ["Detroit Pistons", "Milwaukee Bucks", "Indiana Pacers",
                      "Miami Heat", "New York Knicks"],
    "Indiana Pacers": ["Detroit Pistons", "New York Knicks"],
    "Miami Heat": ["Orlando Magic", "New York Knicks"],
    "Cleveland Cavaliers": ["Orlando Magic", "Washington Wizards", "Miami Heat"],
}

_INTRA_WEST = {
    "Los Angeles Lakers": ["Los Angeles Clippers", "Phoenix Suns", "Sacramento Kings"],
    "Houston Rockets": ["San Antonio Spurs", "Utah Jazz"],
    "San Antonio Spurs": ["Dallas Mavericks", "Los Angeles Lakers", "Phoenix Suns"],
    "Dallas Mavericks": ["Phoenix Suns"],
    "Phoenix Suns": ["Portland Trail Blazers"],
}

_BIGGEST_2019 = {
    "Los Angeles Clippers": ["Los Angeles Lakers"],
    "Boston Celtics": ["Philadelphia 76ers", "Los Angeles Lakers"],
    "Houston Rockets": ["Los Angeles Lakers", "Portland Trail Blazers"],
    "Milwaukee Bucks": ["Toronto Raptors", "Minnesota Timberwolves",
                        "Philadelphia 76ers", "Boston Celtics", "Brookyln Nets"],
}

_BIGGEST_ALL_TIME = {
    "Boston Celtics": ["Los Angeles Lakers", "Philadelphia 76ers"],
    "Los Angeles Lakers": ["Philadelphia 76ers", "Detroit Pistons"],
    "Milwaukee Bucks": ["Minnesota Timberwolves"],
    "Chicago Bulls": ["Utah Jazz", "Detroit Pistons"],
    "Cleveland Cavaliers": ["Golden State Warriors"],
    "San Antonio Spurs": ["Los Angeles Lakers"],
}

WEIGHT_BIGGEST = 1.0
WEIGHT_INTRA = 0.5


def _merge(target: dict[tuple[str, str], float],
           source: dict[str, list[str]], weight: float) -> None:
    for team, rivals in source.items():
        for rival in rivals:
            pair = team_pair(team, rival)
            target[pair] = max(target.get(pair, 0.0), weight)


def seed_rivalries(year: int) -> dict[tuple[str, str], float]:
    """Normalized, deduplicated seed weights for a rivalry snapshot year."""
    if year == RIVALRY_YEAR_CURRENT:
        biggest = _BIGGEST_2019
    elif year == RIVALRY_YEAR_HISTORIC:
        biggest = _BIGGEST_ALL_TIME
    else:
        raise ValueError(
            f"No seed data for {year}; use {RIVALRY_YEAR_CURRENT} or {RIVALRY_YEAR_HISTORIC}"
        )
    weights: dict[tuple[str, str], float] = {}
    _merge(weights, _INTRA_EAST, WEIGHT_INTRA)
    _merge(weights, _INTRA_WEST, WEIGHT_INTRA)
    _merge(weights, biggest, WEIGHT_BIGGEST)
    return weights


def rivalry_year_for(season: int) -> int:
    """Which rivalry snapshot applies to a transfer season.

    2019 transfers use the current snapshot; earlier seasons fall back to the
    historic one (the original project encoded "historic" as year 2018).
    """
    return RIVALRY_YEAR_CURRENT if season >= RIVALRY_YEAR_CURRENT else RIVALRY_YEAR_HISTORIC
