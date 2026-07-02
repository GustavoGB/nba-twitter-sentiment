# NBA Transfer Sentiment vs. Team Rivalry

Does moving to a rival team draw more negative tweets? This project joins
NBA player-transfer data (2016–2019), a curated + algorithmically expanded
team-rivalry graph stored in **Neo4j**, and per-player Twitter sentiment
(VADER) to answer that question.

It is a full refactor of the original Insper "Redes Sociais" course project
([NBA-Twitter-RedesSociais](../NBA-Twitter-RedesSociais)): the notebook
pipeline became a tested Python package with a CLI, the MySQL schema became a
property graph, and all credentials moved to environment variables.

Original finding (reproduced by this pipeline): pooled across 2016–2019,
sentiment and rivalry weight correlate negatively — r ≈ −0.20, p ≈ 0.035.

## Architecture

```
data/raw/ (archived 2016-2019 scrape)                     Neo4j
├── all_players.json ─┐                       ┌──────────────────────────┐
├── signed.json ──────┤   nba-sentiment load  │ (:Player)-[:SIGNED_WITH]─┤►(:Team)
├── waived.json ──────┼──────────────────────►│ (:Player)-[:WAIVED_BY]───┤►(:Team)
├── player_handles.csv┘   + curated seeds     │ (:Team)-[:RIVALRY {year, │
│                                             │           weight}]-(:Team)
└── tweets/<handle>_<year>.json               └────────────┬─────────────┘
        │                                                  │
        ▼ nba-sentiment sentiment (VADER)                  │ nba-sentiment propagate
data/processed/sentiment/<handle>_<year>.json              │ (hidden-rivalries triads)
        │                                                  │
        └────────────► nba-sentiment aggregate ◄───────────┘
                              │
                              ▼
               results/aggregated/analysis_<year>.json
                              │
                              ▼ nba-sentiment report
        results/figures/*.png + correlations.csv (Pearson r, p)
```

The **hidden-rivalries algorithm** is a structural-balance heuristic: in every
team triangle where two edges are confirmed rivalries (weight ≥ 0.5), tension
propagates to the third edge in decaying increments (`dr`, halved per pass).
See `src/nba_sentiment/rivalry/propagation.py` for the exact rules.

## Quickstart (Docker)

```bash
cp .env.example .env            # adjust NEO4J_PASSWORD if you like
docker compose up -d neo4j      # graph db at http://localhost:7474
docker compose run --rm app run-all
```

`run-all` loads the graph, scores all 446 archived tweet files, aggregates
sentiment vs. rivalry per transfer and writes the report to `results/`.

## Quickstart (local)

```bash
uv sync --extra dev             # creates .venv from uv.lock (or: make install)
make test
docker compose up -d neo4j      # or any Neo4j 5 instance
export NEO4J_PASSWORD=nbasentiment
uv run nba-sentiment run-all
```

## CLI

| Command | What it does |
|---|---|
| `load` | Load players, teams, transfers, waivers, handles and seed rivalries into Neo4j |
| `sentiment` | Score raw tweets with VADER into `data/processed/sentiment/` |
| `propagate --year 2019 --dr 0.4 [--write-back]` | Run the hidden-rivalries algorithm; optionally store results on `RIVALRY` relationships |
| `sweep --year 2019` | Run propagation for dr = 0.1 … 0.9 |
| `aggregate [--use-propagated]` | Join sentiment with rivalry weight per transfer, per year |
| `report` | Pearson correlations + scatter plots into `results/` |
| `run-all` | load → sentiment → aggregate → report |

Configuration is environment-only: `NEO4J_URI`, `NEO4J_USER`,
`NEO4J_PASSWORD` (see `.env.example`).

## Graph model

```cypher
(:Player {name, handles})
(:Team {name})
(:Player)-[:SIGNED_WITH {year}]->(:Team)
(:Player)-[:WAIVED_BY  {year}]->(:Team)
(:Team)-[:RIVALRY {year, weight, propagated_weight?, dr?}]->(:Team)
```

`RIVALRY` is undirected in meaning; it is stored once (alphabetical order) and
always matched direction-free. Rivalry snapshots exist for `year: 2019`
(current) and `year: 2018` (the "all-time" view, applied to 2016–2018
transfers). Example — rival-transfer sentiment straight from the graph:

```cypher
MATCH (p:Player)-[:WAIVED_BY {year: 2019}]->(a:Team),
      (p)-[s:SIGNED_WITH {year: 2019}]->(b:Team),
      (a)-[r:RIVALRY {year: 2019}]-(b)
RETURN p.name, a.name, b.name, r.weight ORDER BY r.weight DESC
```

## Data

`data/raw/` is the archived 2016–2019 corpus and is the reference dataset —
tweets from those seasons cannot be re-collected on current API tiers.

| Path | Contents |
|---|---|
| `data/raw/all_players.json` | 4,488 player names (stats.nba.com, incl. historical) |
| `data/raw/signed.json`, `waived.json` | Player signings/waivers per team and year |
| `data/raw/player_handles.csv` | Curated player → Twitter handle mapping |
| `data/raw/tweets/` | 446 files of raw tweets, `<handle>_<year>.json` |

Everything under `data/processed/` and `results/` is regenerable and
gitignored. The optional `ingestion/` modules (`pip install ".[ingestion]"`)
are modernized ports of the original Selenium/tweepy scrapers for collecting
fresh data.

## Differences from the original project

Deliberate fixes made during the refactor:

- **MySQL → Neo4j.** The relational tables were a graph in disguise; the
  domain (transfers, rivalries, triads) now lives in a property graph.
- **Team-name normalization.** "Los Angeles Clippers" and the "Brookyln Nets"
  typo silently failed to match the team table, so e.g. the Clippers–Lakers
  rivalry was dropped from the original analysis. Both are normalized now, so
  recomputed correlations can differ slightly from the notebook outputs.
- **One propagation function** replaces four copy-pasted variants; its
  asymmetric/unreachable `elif` branches were replaced by the documented,
  symmetric triad rules; the dr-sweep no longer produces
  `rivalidades0.30000000000000004.json`-style float filenames.
- **Duplicate rivalry rows** (same pair, both orderings, different weights)
  are impossible: pairs are stored once, higher seed weight wins.
- **Credentials out of git.** The original repo committed live Twitter API
  keys (`twitter_credentials.json`) — those should be revoked. Everything
  here reads from environment variables.
- Deterministic, tested core: `pytest` covers loaders, seeds, propagation,
  sentiment scoring, aggregation and the report.
# nba-twitter-sentiment
