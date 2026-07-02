import json

from nba_sentiment.analysis.aggregate import aggregate_year, save_aggregate


class FakeRepo:
    """Duck-typed stand-in for GraphRepository (no Neo4j needed)."""

    def __init__(self):
        self._signings = {2019: [
            {"player": "Jimmy Butler", "handles": ["JimmyButler"], "team": "Miami Heat"},
            {"player": "No Tweets Guy", "handles": ["NoTweets"], "team": "Utah Jazz"},
            {"player": "Never Waived", "handles": ["nw"], "team": "Chicago Bulls"},
        ]}
        self._waivers = {("Jimmy Butler", 2019): "Philadelphia 76ers",
                         ("No Tweets Guy", 2018): "Boston Celtics"}

    def signings(self, year):
        return self._signings.get(year, [])

    def previous_team(self, player, year):
        return self._waivers.get((player, year)) or self._waivers.get((player, year - 1))

    def rivalry_weight(self, a, b, year, propagated=False):
        assert year == 2019
        return 0.5 if {a, b} == {"Philadelphia 76ers", "Miami Heat"} else 0.0


def test_aggregate_year(tmp_path):
    sentiment_dir = tmp_path / "sentiment"
    sentiment_dir.mkdir()
    (sentiment_dir / "JimmyButler_2019.json").write_text(json.dumps({
        "JimmyButler": [["great!", {"neg": 0, "neu": 0.2, "pos": 0.8, "compound": 0.6}],
                        ["meh", {"neg": 0, "neu": 1.0, "pos": 0, "compound": 0.0}],
                        ["bad", {"neg": 0.7, "neu": 0.3, "pos": 0, "compound": -0.4}]]
    }))

    rows = aggregate_year(FakeRepo(), sentiment_dir, 2019)

    assert set(rows) == {"Jimmy Butler"}  # others lack tweets or a previous team
    row = rows["Jimmy Butler"]
    assert row["from_team"] == "Philadelphia 76ers"
    assert row["to_team"] == "Miami Heat"
    assert row["rivalry_weight"] == 0.5
    assert row["sentiment"] == (0.6 - 0.4) / 2  # zero compound excluded
    assert row["n_tweets"] == 2

    path = save_aggregate(rows, tmp_path / "out", 2019)
    assert json.loads(path.read_text())["Jimmy Butler"]["to_team"] == "Miami Heat"
