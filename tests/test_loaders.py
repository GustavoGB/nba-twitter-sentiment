import json

import pytest

from nba_sentiment.io.loaders import (iter_raw_tweet_files, load_handles,
                                      load_transactions, parse_tweet_entries)


def test_load_transactions_normalizes_teams_and_years(tmp_path):
    path = tmp_path / "signed.json"
    path.write_text(json.dumps({
        "Some Player": [["Los Angeles Clippers", "2019"], ["Boston Celtics", "2018"]],
        "Ghost Player": [["Seattle SuperSonics", "2016"]],
    }))
    moves = load_transactions(path)
    assert moves["Some Player"] == [("LA Clippers", 2019), ("Boston Celtics", 2018)]
    assert "Ghost Player" not in moves  # unknown team rows are dropped, not crashed on


def test_load_handles_strips_bbref_id(tmp_path):
    path = tmp_path / "player_handles.csv"
    path.write_text(
        "Rk,Player,Twitter\n"
        "1,Kareem Abdul-Jabbar\\abdulka01,alaatweets\n"
        "2,LeBron James\\jamesle01,KingJames\n"
    )
    handles = load_handles(path)
    assert handles["Kareem Abdul-Jabbar"] == ["alaatweets"]
    assert handles["LeBron James"] == ["KingJames"]


def test_parse_tweet_entries_strips_trailing_ints():
    entries = [["hello world", "2019-01-01 10:00:00"],
               ["another one", "2019-01-02 11:00:00"],
               2019, 2]
    assert parse_tweet_entries(entries) == [
        ("hello world", "2019-01-01 10:00:00"),
        ("another one", "2019-01-02 11:00:00"),
    ]


def test_iter_raw_tweet_files_parses_handle_with_underscores(tmp_path):
    (tmp_path / "Al_Horford_2016.json").write_text(json.dumps(
        {"Al_Horford": [["great game", "2016-05-01 20:00:00"], 2016, 1]}
    ))
    (tmp_path / "notes.json").write_text("{}")  # no _<year> suffix -> skipped
    results = list(iter_raw_tweet_files(tmp_path))
    assert results == [("Al_Horford", 2016, [("great game", "2016-05-01 20:00:00")])]
