import pytest

from nba_sentiment.rivalry.propagation import propagate_hidden_rivalries

TEAMS3 = ["A", "B", "C"]


def geometric_total(dr, factor=1.0, min_dr=0.01):
    """Sum of factor*dr contributions across passes while dr > min_dr."""
    total = 0.0
    while dr > min_dr:
        total += factor * dr
        dr /= 2
    return total


def test_two_rivals_boost_the_third_edge():
    seeds = {("A", "B"): 1.0, ("A", "C"): 1.0}
    weights, counters = propagate_hidden_rivalries(TEAMS3, seeds, dr=0.4)
    # B-C starts at 0 and gains dr each pass until it crosses the 0.5 threshold,
    # after which the triad is R R R and stops changing: 0.4 + 0.2 = 0.6.
    assert weights[("B", "C")] == pytest.approx(0.6)
    assert counters["two_rivals"] == 2
    assert counters["all_rivals"] > 0


def test_stable_triangle_never_changes():
    seeds = {("A", "B"): 1.0, ("A", "C"): 0.5, ("B", "C"): 0.5}
    weights, counters = propagate_hidden_rivalries(TEAMS3, seeds, dr=0.4)
    assert weights == {("A", "B"): 1.0, ("A", "C"): 0.5, ("B", "C"): 0.5}
    assert counters["two_rivals"] == 0


def test_one_rival_with_partial_support():
    # A-B confirmed; A-C = 0.45 >= dr, so B-C gains dr/2 on the first pass.
    seeds = {("A", "B"): 1.0, ("A", "C"): 0.45}
    weights, counters = propagate_hidden_rivalries(TEAMS3, seeds, dr=0.4)
    assert counters["one_rival_partial"] >= 1
    assert weights[("B", "C")] > 0
    assert weights[("A", "C")] == pytest.approx(0.45), "the supporting edge itself is untouched"


def test_isolated_rivalry_does_not_propagate():
    seeds = {("A", "B"): 1.0}
    weights, counters = propagate_hidden_rivalries(TEAMS3, seeds, dr=0.4)
    assert weights[("A", "C")] == 0.0
    assert weights[("B", "C")] == 0.0
    assert counters["no_propagation"] > 0


def test_all_pairs_present_in_output():
    teams = [f"T{i}" for i in range(10)]
    weights, _ = propagate_hidden_rivalries(teams, {}, dr=0.3)
    assert len(weights) == 45  # C(10, 2)


def test_symmetric_input_order():
    a, _ = propagate_hidden_rivalries(TEAMS3, {("A", "B"): 1.0, ("A", "C"): 1.0}, dr=0.4)
    b, _ = propagate_hidden_rivalries(TEAMS3, {("A", "C"): 1.0, ("A", "B"): 1.0}, dr=0.4)
    assert a == b


def test_invalid_dr_rejected():
    with pytest.raises(ValueError):
        propagate_hidden_rivalries(TEAMS3, {}, dr=0.0)
