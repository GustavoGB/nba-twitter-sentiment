"""Neo4j graph repository.

Graph model (replacing the original project's MySQL schema):

    (:Player {name, handles})
    (:Team {name})
    (:Player)-[:SIGNED_WITH {year}]->(:Team)
    (:Player)-[:WAIVED_BY  {year}]->(:Team)
    (:Team)-[:RIVALRY {year, weight, propagated_weight?, dr?}]->(:Team)

RIVALRY is semantically undirected; it is stored once with the alphabetically
smaller team name on the left and always matched direction-free.
"""

from __future__ import annotations

import logging
from collections import Counter

from neo4j import GraphDatabase

from ..config import Settings

log = logging.getLogger(__name__)


class GraphRepository:
    def __init__(self, driver):
        self._driver = driver

    @classmethod
    def from_settings(cls, settings: Settings) -> "GraphRepository":
        driver = GraphDatabase.driver(
            settings.neo4j_uri,
            auth=(settings.neo4j_user, settings.neo4j_password),
        )
        driver.verify_connectivity()
        return cls(driver)

    def close(self) -> None:
        self._driver.close()

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.close()

    def _run(self, query: str, **params):
        records, _, _ = self._driver.execute_query(query, **params)
        return records

    # -- schema ------------------------------------------------------------

    def init_schema(self) -> None:
        self._run("CREATE CONSTRAINT player_name IF NOT EXISTS "
                  "FOR (p:Player) REQUIRE p.name IS UNIQUE")
        self._run("CREATE CONSTRAINT team_name IF NOT EXISTS "
                  "FOR (t:Team) REQUIRE t.name IS UNIQUE")

    # -- loading -----------------------------------------------------------

    def load_teams(self, names: list[str]) -> None:
        self._run("UNWIND $names AS name MERGE (:Team {name: name})", names=names)

    def load_players(self, names: list[str]) -> None:
        self._run("UNWIND $names AS name MERGE (:Player {name: name})", names=names)

    def set_player_handles(self, handles: dict[str, list[str]]) -> int:
        """Attach Twitter handles; only players already in the graph match."""
        rows = [{"name": n, "handles": h} for n, h in handles.items()]
        records = self._run(
            "UNWIND $rows AS row "
            "MATCH (p:Player {name: row.name}) SET p.handles = row.handles "
            "RETURN count(p) AS n",
            rows=rows,
        )
        return records[0]["n"]

    def _load_moves(self, rel_type: str, moves: dict[str, list[tuple[str, int]]]) -> None:
        rows = [
            {"player": player, "team": team, "year": year}
            for player, entries in moves.items()
            for team, year in entries
        ]
        self._run(
            "UNWIND $rows AS row "
            "MERGE (p:Player {name: row.player}) "
            "MERGE (t:Team {name: row.team}) "
            f"MERGE (p)-[:{rel_type} {{year: row.year}}]->(t)",
            rows=rows,
        )

    def load_signings(self, moves: dict[str, list[tuple[str, int]]]) -> None:
        self._load_moves("SIGNED_WITH", moves)

    def load_waivers(self, moves: dict[str, list[tuple[str, int]]]) -> None:
        self._load_moves("WAIVED_BY", moves)

    def load_rivalries(self, weights: dict[tuple[str, str], float], year: int) -> None:
        rows = [{"a": a, "b": b, "weight": w} for (a, b), w in weights.items()]
        self._run(
            "UNWIND $rows AS row "
            "MATCH (a:Team {name: row.a}), (b:Team {name: row.b}) "
            "MERGE (a)-[r:RIVALRY {year: $year}]->(b) "
            "SET r.weight = row.weight",
            rows=rows, year=year,
        )

    def write_propagated(self, weights: dict[tuple[str, str], float],
                         year: int, dr: float) -> None:
        """Persist algorithm output; only pairs that gained weight are stored."""
        rows = [{"a": a, "b": b, "weight": w}
                for (a, b), w in weights.items() if w > 0]
        self._run(
            "UNWIND $rows AS row "
            "MATCH (a:Team {name: row.a}), (b:Team {name: row.b}) "
            "MERGE (a)-[r:RIVALRY {year: $year}]->(b) "
            "ON CREATE SET r.weight = 0.0 "
            "SET r.propagated_weight = row.weight, r.dr = $dr",
            rows=rows, year=year, dr=dr,
        )

    # -- queries -----------------------------------------------------------

    def teams(self) -> list[str]:
        return [r["name"] for r in
                self._run("MATCH (t:Team) RETURN t.name AS name ORDER BY name")]

    def signings(self, year: int) -> list[dict]:
        return [
            dict(r)
            for r in self._run(
                "MATCH (p:Player)-[s:SIGNED_WITH {year: $year}]->(t:Team) "
                "RETURN p.name AS player, p.handles AS handles, t.name AS team",
                year=year,
            )
        ]

    def previous_team(self, player: str, year: int) -> str | None:
        """Team the player was waived by that season, else the season before."""
        for y in (year, year - 1):
            records = self._run(
                "MATCH (:Player {name: $player})-[:WAIVED_BY {year: $year}]->(t:Team) "
                "RETURN t.name AS name LIMIT 1",
                player=player, year=y,
            )
            if records:
                return records[0]["name"]
        return None

    def rivalry_weights(self, year: int, propagated: bool = False) -> dict[tuple[str, str], float]:
        prop = "coalesce(r.propagated_weight, r.weight)" if propagated else "r.weight"
        records = self._run(
            "MATCH (a:Team)-[r:RIVALRY {year: $year}]->(b:Team) "
            f"RETURN a.name AS a, b.name AS b, {prop} AS weight",
            year=year,
        )
        return {(r["a"], r["b"]): r["weight"] for r in records}

    def rivalry_weight(self, team_a: str, team_b: str, year: int,
                       propagated: bool = False) -> float:
        prop = "coalesce(r.propagated_weight, r.weight)" if propagated else "r.weight"
        records = self._run(
            "MATCH (a:Team {name: $a})-[r:RIVALRY {year: $year}]-(b:Team {name: $b}) "
            f"RETURN {prop} AS weight LIMIT 1",
            a=team_a, b=team_b, year=year,
        )
        return float(records[0]["weight"]) if records else 0.0

    def stats(self) -> Counter:
        counts: Counter = Counter()
        for label in ("Player", "Team"):
            counts[label] = self._run(
                f"MATCH (n:{label}) RETURN count(n) AS n")[0]["n"]
        for rel in ("SIGNED_WITH", "WAIVED_BY", "RIVALRY"):
            counts[rel] = self._run(
                f"MATCH ()-[r:{rel}]->() RETURN count(r) AS n")[0]["n"]
        return counts
