import pytest

from nba_sentiment.rivalries import (RIVALRY_YEAR_CURRENT,
                                     RIVALRY_YEAR_HISTORIC, rivalry_year_for,
                                     seed_rivalries)
from nba_sentiment.teams import TEAMS


@pytest.mark.parametrize("year", [RIVALRY_YEAR_CURRENT, RIVALRY_YEAR_HISTORIC])
def test_seeds_are_normalized_and_valid(year):
    weights = seed_rivalries(year)
    valid = set(TEAMS)
    for (a, b), w in weights.items():
        assert a in valid and b in valid
        assert a < b, "pairs must be stored in alphabetical order"
        assert w in (0.5, 1.0)


def test_clippers_lakers_rivalry_survives_normalization():
    # Dropped silently in the original project due to the name mismatch.
    weights = seed_rivalries(RIVALRY_YEAR_CURRENT)
    assert weights[("LA Clippers", "Los Angeles Lakers")] == 1.0


def test_biggest_weight_wins_over_intra():
    weights = seed_rivalries(RIVALRY_YEAR_CURRENT)
    # Celtics-76ers is both intra-division (0.5) and "biggest" (1.0).
    assert weights[("Boston Celtics", "Philadelphia 76ers")] == 1.0


def test_rivalry_year_mapping():
    assert rivalry_year_for(2019) == RIVALRY_YEAR_CURRENT
    for season in (2016, 2017, 2018):
        assert rivalry_year_for(season) == RIVALRY_YEAR_HISTORIC


def test_unknown_snapshot_year_rejected():
    with pytest.raises(ValueError):
        seed_rivalries(2020)
