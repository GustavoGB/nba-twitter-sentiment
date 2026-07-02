"""The "hidden rivalries" triad-propagation algorithm.

A structural-balance heuristic over the complete team graph: if two sides of a
triangle are strong rivalries, tension propagates to the third side. Starting
from the curated seed weights, each pass over all triads nudges edges up, then
the increment ``dr`` halves; the process stops once ``dr`` decays below
``min_dr``, so additions form a converging geometric series.

Per triad, with ``threshold`` (default 0.5) marking a confirmed rivalry "R":

- R R R  -> nothing to do
- R R x  -> the third edge gains ``dr``
- R y x  (y >= dr)    -> the weakest edge gains ``dr / 2``
- R y x  (y >= dr/2)  -> the weakest edge gains ``dr / 4``
- R x x  -> nothing (maybe next pass)

Edges mutate during a pass, so later triads see earlier boosts — that feedback
is intentional and inherited from the original design. The original notebook
implementation had asymmetric/unreachable ``elif`` branches (some boosted the
already-strong edge); this version applies the documented intent symmetrically.
"""

from __future__ import annotations

from collections import Counter
from itertools import combinations

Pair = tuple[str, str]


def _key(a: str, b: str) -> Pair:
    return (a, b) if a < b else (b, a)


def propagate_hidden_rivalries(
    teams: list[str],
    seed_weights: dict[Pair, float],
    dr: float,
    threshold: float = 0.5,
    min_dr: float = 0.01,
) -> tuple[dict[Pair, float], Counter]:
    """Return (propagated weights over all team pairs, per-case counters)."""
    if not 0 < dr <= 1:
        raise ValueError(f"dr must be in (0, 1], got {dr}")
    nodes = sorted(teams)
    weights = {_key(a, b): 0.0 for a, b in combinations(nodes, 2)}
    for (a, b), w in seed_weights.items():
        weights[_key(a, b)] = w

    counters: Counter = Counter()
    while dr > min_dr:
        for n, m, l in combinations(nodes, 3):
            edges = [_key(n, m), _key(n, l), _key(m, l)]
            values = [weights[e] for e in edges]
            confirmed = [i for i, w in enumerate(values) if w >= threshold]

            if len(confirmed) == 3:
                counters["all_rivals"] += 1
            elif len(confirmed) == 2:
                third = ({0, 1, 2} - set(confirmed)).pop()
                weights[edges[third]] += dr
                counters["two_rivals"] += 1
            elif len(confirmed) == 1:
                rest = [i for i in (0, 1, 2) if i != confirmed[0]]
                stronger, weaker = sorted(rest, key=lambda i: values[i], reverse=True)
                if values[stronger] >= dr:
                    weights[edges[weaker]] += dr / 2
                    counters["one_rival_partial"] += 1
                elif values[stronger] >= dr / 2:
                    weights[edges[weaker]] += dr / 4
                    counters["one_rival_faint"] += 1
                else:
                    counters["no_propagation"] += 1
            else:
                counters["no_propagation"] += 1
        dr /= 2
    return weights, counters
