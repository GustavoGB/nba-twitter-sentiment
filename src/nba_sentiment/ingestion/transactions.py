"""Parse NBA transaction strings into signings/waivers (port of scrapper_v3.py).

The Selenium click-through of stats.nba.com/transactions is intentionally not
reproduced — the 2019 markup is gone. What is preserved is the text-parsing
logic, so any freshly obtained transaction feed can be converted into the
signed.json / waived.json shape the pipeline consumes.
"""

from __future__ import annotations

import json
from collections import defaultdict
from pathlib import Path

from ..teams import TEAMS


def parse_transaction(text: str, year: int,
                      players: list[str]) -> tuple[str, str, str, int] | None:
    """Extract (kind, player, team, year) from a free-text transaction line.

    kind is "signed" or "waived"; re-signings and unmatched lines return None.
    """
    lowered = text.lower()
    if "re-signed" in lowered:
        return None
    if "signed" in lowered:
        kind = "signed"
    elif "waived" in lowered:
        kind = "waived"
    else:
        return None

    player = next((p for p in players if p in text), None)
    team = next((t for t in TEAMS if t in text), None)
    if player is None or team is None:
        return None
    return kind, player, team, year


def build_transaction_files(transactions: list[tuple[str, int]],
                            players: list[str], out_dir: Path) -> tuple[int, int]:
    """Write signed.json / waived.json from (text, year) transaction lines."""
    signed: dict[str, list] = defaultdict(list)
    waived: dict[str, list] = defaultdict(list)
    for text, year in transactions:
        parsed = parse_transaction(text, year, players)
        if parsed is None:
            continue
        kind, player, team, year = parsed
        (signed if kind == "signed" else waived)[player].append([team, str(year)])
    for name, data in (("signed.json", signed), ("waived.json", waived)):
        with open(out_dir / name, "w") as f:
            json.dump(data, f, indent=2)
    return len(signed), len(waived)
