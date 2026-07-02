"""Join transfers, rivalry weights and tweet sentiment into per-year tables.

For every player signed in a season whose previous team is known (waived that
season or the one before) and differs from the new team, compute the mean
non-zero VADER compound of their tweets that year and pair it with the rivalry
weight between the two teams. This replaces the per-year copy-paste cells of
the original ``Grafos.ipynb``.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from ..rivalries import rivalry_year_for
from ..sentiment.analyzer import mean_compound

log = logging.getLogger(__name__)


def aggregate_year(repo, sentiment_dir: Path, year: int,
                   use_propagated: bool = False) -> dict[str, dict]:
    """Returns {player: {from_team, to_team, rivalry_weight, sentiment, n_tweets}}."""
    rows: dict[str, dict] = {}
    rivalry_year = rivalry_year_for(year)
    for signing in repo.signings(year):
        player, new_team = signing["player"], signing["team"]
        old_team = repo.previous_team(player, year)
        if old_team is None or old_team == new_team:
            continue
        sentiment = None
        for handle in signing.get("handles") or []:
            path = sentiment_dir / f"{handle}_{year}.json"
            if path.exists():
                sentiment = mean_compound(path)
                if sentiment is not None:
                    break
        if sentiment is None:
            continue
        mean, n_tweets = sentiment
        rows[player] = {
            "from_team": old_team,
            "to_team": new_team,
            "rivalry_weight": repo.rivalry_weight(
                old_team, new_team, rivalry_year, propagated=use_propagated),
            "sentiment": mean,
            "n_tweets": n_tweets,
        }
    return rows


def save_aggregate(rows: dict[str, dict], out_dir: Path, year: int) -> Path:
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"analysis_{year}.json"
    with open(path, "w") as f:
        json.dump(rows, f, indent=2)
    log.info("Wrote %d transfers to %s", len(rows), path)
    return path
