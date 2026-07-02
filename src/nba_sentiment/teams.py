"""Canonical NBA team names and normalization.

The scraped transaction data (stats.nba.com) uses "LA Clippers"; the curated
rivalry lists used "Los Angeles Clippers" and contained a "Brookyln Nets" typo.
In the original project those mismatches made rivalry inserts fail silently,
dropping the Clippers-Lakers rivalry entirely. Everything here goes through
`normalize_team` so a single spelling survives.
"""

from __future__ import annotations

TEAMS: tuple[str, ...] = (
    "Atlanta Hawks",
    "Boston Celtics",
    "Brooklyn Nets",
    "Charlotte Hornets",
    "Chicago Bulls",
    "Cleveland Cavaliers",
    "Dallas Mavericks",
    "Denver Nuggets",
    "Detroit Pistons",
    "Golden State Warriors",
    "Houston Rockets",
    "Indiana Pacers",
    "LA Clippers",
    "Los Angeles Lakers",
    "Memphis Grizzlies",
    "Miami Heat",
    "Milwaukee Bucks",
    "Minnesota Timberwolves",
    "New Orleans Pelicans",
    "New York Knicks",
    "Oklahoma City Thunder",
    "Orlando Magic",
    "Philadelphia 76ers",
    "Phoenix Suns",
    "Portland Trail Blazers",
    "Sacramento Kings",
    "San Antonio Spurs",
    "Toronto Raptors",
    "Utah Jazz",
    "Washington Wizards",
)

_ALIASES: dict[str, str] = {
    "Los Angeles Clippers": "LA Clippers",
    "Brookyln Nets": "Brooklyn Nets",
}

_VALID = frozenset(TEAMS)


def normalize_team(name: str) -> str:
    """Return the canonical spelling, raising on unknown teams."""
    canonical = _ALIASES.get(name.strip(), name.strip())
    if canonical not in _VALID:
        raise ValueError(f"Unknown NBA team: {name!r}")
    return canonical


def team_pair(a: str, b: str) -> tuple[str, str]:
    """Normalized, alphabetically ordered pair — rivalries are undirected."""
    a, b = normalize_team(a), normalize_team(b)
    if a == b:
        raise ValueError(f"A team cannot rival itself: {a!r}")
    return (a, b) if a < b else (b, a)
