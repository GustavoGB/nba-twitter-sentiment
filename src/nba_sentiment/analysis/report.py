"""Correlation report: does rivalry intensity relate to transfer sentiment?

Computes Pearson r (scipy) per season and pooled, prints a summary table and
saves one scatter plot per season plus a pooled one.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

log = logging.getLogger(__name__)

# Validated default palette (dataviz reference instance, light mode).
SURFACE = "#fcfcfb"
SERIES = "#2a78d6"      # categorical slot 1
TREND = "#1c5cab"       # darker step of the same hue
INK_PRIMARY = "#0b0b0b"
INK_SECONDARY = "#52514e"
GRID = "#e8e7e4"


def load_aggregated(aggregated_dir: Path, years: list[int]) -> pd.DataFrame:
    """Load analysis_<year>.json files into one tidy frame.

    Accepts both this project's row format and the legacy
    ``{player: [sentiment, weight]}`` format of the original dict_analise files.
    """
    frames = []
    for year in years:
        path = aggregated_dir / f"analysis_{year}.json"
        if not path.exists():
            log.warning("Missing %s, skipping year %d", path, year)
            continue
        with open(path) as f:
            data = json.load(f)
        rows = []
        for player, value in data.items():
            if isinstance(value, dict):
                rows.append((player, value["sentiment"], value["rivalry_weight"]))
            else:  # legacy [sentiment, weight]
                rows.append((player, value[0], value[1]))
        frame = pd.DataFrame(rows, columns=["player", "sentiment", "rivalry_weight"])
        frame["year"] = year
        frames.append(frame)
    if not frames:
        raise FileNotFoundError(f"No aggregated files found in {aggregated_dir}")
    return pd.concat(frames, ignore_index=True)


def correlations(df: pd.DataFrame) -> pd.DataFrame:
    """Pearson r and p-value per year plus pooled."""
    rows = []
    groups = [(str(y), g) for y, g in df.groupby("year")] + [("pooled", df)]
    for label, group in groups:
        r, p = stats.pearsonr(group["rivalry_weight"], group["sentiment"])
        rows.append({"period": label, "n": len(group), "r": r, "p": p})
    return pd.DataFrame(rows)


def _scatter(df: pd.DataFrame, title: str, out_path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 5), dpi=150)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)

    x, y = df["rivalry_weight"], df["sentiment"]
    ax.scatter(x, y, s=60, color=SERIES, edgecolors=SURFACE, linewidths=1.5, zorder=3)

    r, p = stats.pearsonr(x, y)
    if x.nunique() > 1:
        slope, intercept = np.polyfit(x, y, 1)
        xs = np.linspace(x.min(), x.max(), 2)
        ax.plot(xs, slope * xs + intercept, color=TREND, linewidth=2, zorder=2)
    ax.annotate(f"r = {r:.3f}   p = {p:.3f}   n = {len(df)}",
                xy=(0.02, 0.98), xycoords="axes fraction", va="top",
                fontsize=10, color=INK_SECONDARY)

    ax.set_title(title, color=INK_PRIMARY, fontsize=13, loc="left", pad=12)
    ax.set_xlabel("Rivalry weight (from team → to team)", color=INK_SECONDARY)
    ax.set_ylabel("Mean tweet sentiment (VADER compound)", color=INK_SECONDARY)
    ax.grid(True, color=GRID, linewidth=0.8, zorder=0)
    ax.tick_params(colors=INK_SECONDARY)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)
    for spine in ("left", "bottom"):
        ax.spines[spine].set_color(GRID)

    fig.tight_layout()
    fig.savefig(out_path, facecolor=SURFACE)
    plt.close(fig)


def run_report(aggregated_dir: Path, figures_dir: Path, years: list[int]) -> pd.DataFrame:
    df = load_aggregated(aggregated_dir, years)
    figures_dir.mkdir(parents=True, exist_ok=True)
    for year, group in df.groupby("year"):
        _scatter(group, f"Transfer sentiment vs. team rivalry — {year}",
                 figures_dir / f"sentiment_vs_rivalry_{year}.png")
    _scatter(df, "Transfer sentiment vs. team rivalry — all seasons",
             figures_dir / "sentiment_vs_rivalry_pooled.png")
    summary = correlations(df)
    summary.to_csv(aggregated_dir / "correlations.csv", index=False)
    return summary
