import pytest

from nba_sentiment.teams import TEAMS, normalize_team, team_pair


def test_thirty_unique_teams():
    assert len(TEAMS) == 30
    assert len(set(TEAMS)) == 30


def test_normalize_canonical_passthrough():
    assert normalize_team("Boston Celtics") == "Boston Celtics"


def test_normalize_fixes_original_data_bugs():
    assert normalize_team("Los Angeles Clippers") == "LA Clippers"
    assert normalize_team("Brookyln Nets") == "Brooklyn Nets"


def test_normalize_rejects_unknown():
    with pytest.raises(ValueError):
        normalize_team("Seattle SuperSonics")


def test_team_pair_is_order_independent():
    assert team_pair("Utah Jazz", "Atlanta Hawks") == ("Atlanta Hawks", "Utah Jazz")
    assert team_pair("Atlanta Hawks", "Utah Jazz") == ("Atlanta Hawks", "Utah Jazz")


def test_team_pair_rejects_self_rivalry():
    with pytest.raises(ValueError):
        team_pair("Miami Heat", "Miami Heat")
