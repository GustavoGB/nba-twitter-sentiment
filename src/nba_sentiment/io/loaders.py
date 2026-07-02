"""Readers for the archived raw data (scraped 2016-2019, no longer re-scrapable).

File formats preserved from the original project:

- ``all_players.json``      list of player names
- ``signed.json``           {player: [[team, "year"], ...]}  (signings)
- ``waived.json``           {player: [[team, "year"], ...]}  (waivers)
- ``player_handles.csv``    "Rk,Player,Twitter" rows; Player embeds a
                            basketball-reference id after a backslash
- ``tweets/<handle>_<year>.json``
                            {handle: [[text, "YYYY-MM-DD HH:MM:SS"], ..., year, count]}
                            The trailing integers are legacy bookkeeping and are
                            stripped on load.
"""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path
from typing import Iterator

from ..teams import normalize_team

log = logging.getLogger(__name__)


def load_players(path: Path) -> list[str]:
    with open(path) as f:
        return json.load(f)


def load_transactions(path: Path) -> dict[str, list[tuple[str, int]]]:
    """Load signed.json / waived.json, normalizing team names and year types."""
    with open(path) as f:
        raw = json.load(f)
    moves: dict[str, list[tuple[str, int]]] = {}
    for player, entries in raw.items():
        parsed = []
        for team, year in entries:
            try:
                parsed.append((normalize_team(team), int(year)))
            except ValueError as exc:
                log.warning("Skipping move for %s: %s", player, exc)
        if parsed:
            moves[player] = parsed
    return moves


def load_handles(path: Path) -> dict[str, list[str]]:
    """Player name -> Twitter handles, from the curated player_handles.csv."""
    handles: dict[str, list[str]] = {}
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            # "Kareem Abdul-Jabbar\abdulka01" -> keep only the display name
            name = row["Player"].split("\\")[0].strip()
            handle = row["Twitter"].strip()
            if name and handle:
                handles.setdefault(name, []).append(handle)
    return handles


def parse_tweet_entries(entries: list) -> list[tuple[str, str]]:
    """Strip the legacy trailing integers and return (text, timestamp) pairs."""
    pairs = []
    for item in entries:
        if isinstance(item, int):  # trailing year/count markers
            continue
        if isinstance(item, list) and len(item) == 2 and isinstance(item[0], str):
            pairs.append((item[0], str(item[1])))
    return pairs


def iter_raw_tweet_files(tweets_dir: Path) -> Iterator[tuple[str, int, list[tuple[str, str]]]]:
    """Yield (handle, year, tweets) for every ``<handle>_<year>.json`` file."""
    for path in sorted(tweets_dir.glob("*.json")):
        handle, _, year_part = path.stem.rpartition("_")
        if not handle or not year_part.isdigit():
            log.warning("Skipping unrecognized tweet file name: %s", path.name)
            continue
        with open(path) as f:
            data = json.load(f)
        if handle not in data:
            log.warning("Skipping %s: key %r not found", path.name, handle)
            continue
        yield handle, int(year_part), parse_tweet_entries(data[handle])
