"""Command-line entry point: `nba-sentiment <command>`."""

from __future__ import annotations

import argparse
import json
import logging
import sys

from .config import Settings

log = logging.getLogger("nba_sentiment")

DEFAULT_YEARS = [2016, 2017, 2018, 2019]


def _repo(settings: Settings):
    from .db.repository import GraphRepository

    return GraphRepository.from_settings(settings)


def cmd_init_db(settings: Settings, args) -> None:
    with _repo(settings) as repo:
        repo.init_schema()
    print("Constraints created.")


def cmd_load(settings: Settings, args) -> None:
    from .io import loaders
    from .rivalries import (RIVALRY_YEAR_CURRENT, RIVALRY_YEAR_HISTORIC,
                            seed_rivalries)
    from .teams import TEAMS

    players = loaders.load_players(settings.raw_dir / "all_players.json")
    signed = loaders.load_transactions(settings.raw_dir / "signed.json")
    waived = loaders.load_transactions(settings.raw_dir / "waived.json")
    handles = loaders.load_handles(settings.handles_csv)

    with _repo(settings) as repo:
        repo.init_schema()
        repo.load_teams(list(TEAMS))
        repo.load_players(players)
        repo.load_signings(signed)
        repo.load_waivers(waived)
        matched = repo.set_player_handles(handles)
        for year in (RIVALRY_YEAR_CURRENT, RIVALRY_YEAR_HISTORIC):
            repo.load_rivalries(seed_rivalries(year), year)
        counts = repo.stats()
    print(f"Handles attached to {matched} players.")
    for key, value in counts.items():
        print(f"  {key}: {value}")


def cmd_sentiment(settings: Settings, args) -> None:
    from .sentiment.analyzer import analyze_directory

    written = analyze_directory(settings.raw_tweets_dir, settings.sentiment_dir,
                                skip_existing=not args.force)
    print(f"Scored {written} tweet files into {settings.sentiment_dir}")


def _run_propagation(settings: Settings, year: int, dr: float, write_back: bool):
    from .rivalry.propagation import propagate_hidden_rivalries

    with _repo(settings) as repo:
        teams = repo.teams()
        seeds = repo.rivalry_weights(year)
        weights, counters = propagate_hidden_rivalries(teams, seeds, dr)
        if write_back:
            repo.write_propagated(weights, year, dr)

    settings.rivalries_dir.mkdir(parents=True, exist_ok=True)
    out = settings.rivalries_dir / f"rivalries_{year}_dr{dr:.1f}.json"
    with open(out, "w") as f:
        json.dump({f"{a}|{b}": w for (a, b), w in sorted(weights.items())},
                  f, indent=2)
    print(f"{year} dr={dr:.1f}: {dict(counters)} -> {out}"
          + (" (written back to Neo4j)" if write_back else ""))


def cmd_propagate(settings: Settings, args) -> None:
    _run_propagation(settings, args.year, args.dr, args.write_back)


def cmd_sweep(settings: Settings, args) -> None:
    for step in range(1, 10):  # dr = 0.1 .. 0.9, no float accumulation
        _run_propagation(settings, args.year, step / 10, write_back=False)


def cmd_aggregate(settings: Settings, args) -> None:
    from .analysis.aggregate import aggregate_year, save_aggregate

    with _repo(settings) as repo:
        for year in args.years:
            rows = aggregate_year(repo, settings.sentiment_dir, year,
                                  use_propagated=args.use_propagated)
            save_aggregate(rows, settings.aggregated_dir, year)
            print(f"{year}: {len(rows)} transfers with sentiment")


def cmd_report(settings: Settings, args) -> None:
    from .analysis.report import run_report

    summary = run_report(settings.aggregated_dir, settings.figures_dir, args.years)
    print(summary.to_string(index=False,
                            formatters={"r": "{:.4f}".format, "p": "{:.4f}".format}))
    print(f"Figures saved to {settings.figures_dir}")


def cmd_run_all(settings: Settings, args) -> None:
    cmd_load(settings, args)
    args.force = False
    cmd_sentiment(settings, args)
    args.use_propagated = False
    cmd_aggregate(settings, args)
    cmd_report(settings, args)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="nba-sentiment",
        description="NBA transfer sentiment vs. team rivalry pipeline (Neo4j)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("init-db", help="create Neo4j constraints")
    sub.add_parser("load", help="load players, teams, transfers and rivalries into Neo4j")

    p = sub.add_parser("sentiment", help="score raw tweets with VADER")
    p.add_argument("--force", action="store_true", help="re-score existing files")

    p = sub.add_parser("propagate", help="run the hidden-rivalries triad algorithm")
    p.add_argument("--year", type=int, default=2019, choices=[2018, 2019])
    p.add_argument("--dr", type=float, default=0.4)
    p.add_argument("--write-back", action="store_true",
                   help="store propagated weights on RIVALRY relationships")

    p = sub.add_parser("sweep", help="propagate for dr = 0.1 .. 0.9")
    p.add_argument("--year", type=int, default=2019, choices=[2018, 2019])

    p = sub.add_parser("aggregate", help="join sentiment with rivalry per transfer")
    p.add_argument("--years", type=int, nargs="+", default=DEFAULT_YEARS)
    p.add_argument("--use-propagated", action="store_true",
                   help="use propagated rivalry weights where available")

    p = sub.add_parser("report", help="correlations and scatter plots")
    p.add_argument("--years", type=int, nargs="+", default=DEFAULT_YEARS)

    p = sub.add_parser("run-all", help="load + sentiment + aggregate + report")
    p.add_argument("--years", type=int, nargs="+", default=DEFAULT_YEARS)

    args = parser.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    settings = Settings.from_env()

    commands = {
        "init-db": cmd_init_db,
        "load": cmd_load,
        "sentiment": cmd_sentiment,
        "propagate": cmd_propagate,
        "sweep": cmd_sweep,
        "aggregate": cmd_aggregate,
        "report": cmd_report,
        "run-all": cmd_run_all,
    }
    try:
        commands[args.command](settings, args)
    except Exception as exc:  # surface a clean message, not a stack trace
        log.error("%s", exc)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
