import json

import pytest

from nba_sentiment.analysis.report import correlations, load_aggregated, run_report


def _write(tmp_path, year, data):
    (tmp_path / f"analysis_{year}.json").write_text(json.dumps(data))


def test_load_aggregated_supports_both_formats(tmp_path):
    _write(tmp_path, 2019, {"New Guy": {"sentiment": 0.2, "rivalry_weight": 1.0,
                                        "from_team": "A", "to_team": "B", "n_tweets": 5}})
    _write(tmp_path, 2018, {"Legacy Guy": [0.1, 0.5]})  # original dict_analise shape
    df = load_aggregated(tmp_path, [2018, 2019])
    assert len(df) == 2
    assert set(df.columns) == {"player", "sentiment", "rivalry_weight", "year"}


def test_correlations_perfect_negative(tmp_path):
    _write(tmp_path, 2019, {f"p{i}": [0.5 - 0.1 * i, 0.1 * i] for i in range(5)})
    df = load_aggregated(tmp_path, [2019])
    summary = correlations(df)
    pooled = summary[summary["period"] == "pooled"].iloc[0]
    assert pooled["r"] == pytest.approx(-1.0)


def test_run_report_writes_figures(tmp_path):
    _write(tmp_path, 2019, {f"p{i}": [0.4 - 0.15 * i, 0.2 * i] for i in range(6)})
    figures = tmp_path / "figures"
    summary = run_report(tmp_path, figures, [2019])
    assert (figures / "sentiment_vs_rivalry_2019.png").exists()
    assert (figures / "sentiment_vs_rivalry_pooled.png").exists()
    assert (tmp_path / "correlations.csv").exists()
    assert len(summary) == 2  # 2019 + pooled
