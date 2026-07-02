"""Environment-driven settings (no credentials in code)."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path


@dataclass(frozen=True)
class Settings:
    neo4j_uri: str = "bolt://localhost:7687"
    neo4j_user: str = "neo4j"
    neo4j_password: str = "nbasentiment"
    data_dir: Path = field(default_factory=lambda: Path("data"))
    results_dir: Path = field(default_factory=lambda: Path("results"))

    @classmethod
    def from_env(cls) -> "Settings":
        return cls(
            neo4j_uri=os.environ.get("NEO4J_URI", cls.neo4j_uri),
            neo4j_user=os.environ.get("NEO4J_USER", cls.neo4j_user),
            neo4j_password=os.environ.get("NEO4J_PASSWORD", cls.neo4j_password),
            data_dir=Path(os.environ.get("DATA_DIR", "data")),
            results_dir=Path(os.environ.get("RESULTS_DIR", "results")),
        )

    # Canonical locations inside data_dir / results_dir.
    @property
    def raw_dir(self) -> Path:
        return self.data_dir / "raw"

    @property
    def raw_tweets_dir(self) -> Path:
        return self.raw_dir / "tweets"

    @property
    def handles_csv(self) -> Path:
        return self.raw_dir / "player_handles.csv"

    @property
    def sentiment_dir(self) -> Path:
        return self.data_dir / "processed" / "sentiment"

    @property
    def aggregated_dir(self) -> Path:
        return self.results_dir / "aggregated"

    @property
    def figures_dir(self) -> Path:
        return self.results_dir / "figures"

    @property
    def rivalries_dir(self) -> Path:
        return self.results_dir / "rivalries"
