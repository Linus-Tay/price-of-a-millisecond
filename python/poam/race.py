"""The hot loop: who wins each race, and what it pays (SPEC.md section 5).

Two Python versions of the same function. `profit_curve_loop` is the plain,
readable reference. `profit_curve_numpy` does the same sums with array operations.
The Rust version lives in rust/src/lib.rs and must match both exactly.
"""

from __future__ import annotations

from collections.abc import Sequence

import numpy as np

from .market import Opportunities


def profit_curve_loop(edge_cents: Sequence[int], rival_ns: Sequence[int], stale_ns: Sequence[int], delays_ns: Sequence[int]) -> list[int]:
    """For each of our delays L, add up the edge of every race we win.

    We win when the trade is worth taking, we beat the rival (a tie goes to the
    rival) and we arrive before the slow venue fixes its quote.
    """
    profits = []
    races = list(zip(edge_cents, rival_ns, stale_ns))
    for delay in delays_ns:
        total = 0
        for edge, rival, stale in races:
            if edge > 0 and delay < rival and delay < stale:
                total += edge
        profits.append(total)
    return profits


def profit_curve_numpy(opps: Opportunities, delays_ns: np.ndarray) -> np.ndarray:
    """Same answer as the loop. Sorting by the race deadline turns each delay into one
    binary search and one lookup in a running total."""
    worth = opps.edge_cents > 0
    edge = opps.edge_cents[worth]
    deadline = np.minimum(opps.rival_ns[worth], opps.stale_ns[worth])  # we must arrive strictly before this
    order = np.argsort(deadline, kind="stable")
    deadline, edge = deadline[order], edge[order]
    # suffix[i] = total edge of races i.. (those with the largest deadlines)
    suffix = np.concatenate((np.cumsum(edge[::-1])[::-1], [0])).astype(np.int64)
    first_winnable = np.searchsorted(deadline, np.asarray(delays_ns, dtype=np.int64), side="right")
    return suffix[first_winnable]


def wins(opps: Opportunities, delay_ns: int) -> tuple[int, int]:
    """(races won, races worth taking) at one delay: used for the closed-form check."""
    worth = opps.edge_cents > 0
    won = worth & (delay_ns < opps.rival_ns) & (delay_ns < opps.stale_ns)
    return int(won.sum()), int(worth.sum())
