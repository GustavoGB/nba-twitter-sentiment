"""VADER sentiment scoring of the archived raw tweets.

Reads ``data/raw/tweets/<handle>_<year>.json`` and writes
``data/processed/sentiment/<handle>_<year>.json`` shaped as
``{handle: [[text, {"neg", "neu", "pos", "compound"}], ...]}`` — the same
structure the original project's ``analises/`` files used, minus the legacy
trailing integers.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

from ..io.loaders import iter_raw_tweet_files

log = logging.getLogger(__name__)


def analyze_directory(raw_dir: Path, out_dir: Path, skip_existing: bool = True) -> int:
    """Score every raw tweet file; returns the number of files written."""
    analyzer = SentimentIntensityAnalyzer()
    out_dir.mkdir(parents=True, exist_ok=True)
    written = 0
    for handle, year, tweets in iter_raw_tweet_files(raw_dir):
        out_path = out_dir / f"{handle}_{year}.json"
        if skip_existing and out_path.exists():
            continue
        scored = [[text, analyzer.polarity_scores(text)] for text, _ts in tweets]
        with open(out_path, "w") as f:
            json.dump({handle: scored}, f, indent=2)
        written += 1
        if written % 50 == 0:
            log.info("Scored %d files...", written)
    return written


def mean_compound(sentiment_path: Path) -> tuple[float, int] | None:
    """Mean of the non-zero compound scores in one scored file.

    Exactly-zero compounds are treated as no-signal (empty, non-English or
    purely neutral tweets) and excluded, matching the original aggregation.
    Returns (mean, n_scores) or None when there is no usable signal.
    """
    with open(sentiment_path) as f:
        data = json.load(f)
    scores = [
        entry[1]["compound"]
        for entries in data.values()
        for entry in entries
        if isinstance(entry, list) and len(entry) == 2
        and isinstance(entry[1], dict) and entry[1].get("compound")
    ]
    if not scores:
        return None
    return sum(scores) / len(scores), len(scores)
