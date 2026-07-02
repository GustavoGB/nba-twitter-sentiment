import json

from nba_sentiment.sentiment.analyzer import analyze_directory, mean_compound


def _write_raw(tmp_path, handle="TestPlayer", year=2019):
    raw = tmp_path / "raw"
    raw.mkdir()
    (raw / f"{handle}_{year}.json").write_text(json.dumps({handle: [
        ["I love this team, amazing win!", "2019-01-01 10:00:00"],
        ["This is terrible, awful trade", "2019-01-02 11:00:00"],
        ["xyzzy", "2019-01-03 12:00:00"],  # no sentiment signal -> compound 0.0
        year, 3,
    ]}))
    return raw


def test_analyze_directory_scores_and_skips_existing(tmp_path):
    raw = _write_raw(tmp_path)
    out = tmp_path / "out"
    assert analyze_directory(raw, out) == 1
    assert analyze_directory(raw, out) == 0  # skip_existing

    data = json.loads((out / "TestPlayer_2019.json").read_text())
    scored = data["TestPlayer"]
    assert len(scored) == 3
    assert scored[0][1]["compound"] > 0.5
    assert scored[1][1]["compound"] < -0.5
    assert scored[2][1]["compound"] == 0.0


def test_mean_compound_excludes_zero_signal(tmp_path):
    raw = _write_raw(tmp_path)
    out = tmp_path / "out"
    analyze_directory(raw, out)
    mean, n = mean_compound(out / "TestPlayer_2019.json")
    assert n == 2  # the zero-compound tweet is excluded
    data = json.loads((out / "TestPlayer_2019.json").read_text())
    expected = (data["TestPlayer"][0][1]["compound"]
                + data["TestPlayer"][1][1]["compound"]) / 2
    assert mean == expected


def test_mean_compound_none_when_no_signal(tmp_path):
    path = tmp_path / "Empty_2019.json"
    path.write_text(json.dumps({"Empty": [["zzzz", {"neg": 0, "neu": 1, "pos": 0, "compound": 0.0}]]}))
    assert mean_compound(path) is None
