"""The hot loop: hand-checked cases plus property tests."""

import numpy as np
from hypothesis import given, settings
from hypothesis import strategies as st

from poam.market import Opportunities
from poam.race import profit_curve_loop, profit_curve_numpy


def opps(rows):
    a = np.array(rows, dtype=np.int64).reshape(-1, 3)
    return Opportunities(a[:, 0].copy(), a[:, 1].copy(), a[:, 2].copy())


def both(rows, delays):
    o = opps(rows)
    loop = profit_curve_loop(o.edge_cents.tolist(), o.rival_ns.tolist(), o.stale_ns.tolist(), delays)
    fast = profit_curve_numpy(o, np.array(delays, dtype=np.int64)).tolist()
    assert loop == fast
    return loop


def test_tie_goes_to_the_rival():
    assert both([(100, 500, 1_000)], [499, 500]) == [100, 0]


def test_slow_venue_fixing_its_quote_ends_the_race():
    assert both([(100, 1_000, 300)], [299, 300]) == [100, 0]


def test_jumps_not_worth_taking_are_skipped():
    assert both([(0, 10, 10), (-30, 10, 10), (70, 10, 10)], [0]) == [70]


def test_no_jumps_no_profit():
    assert both([], [0, 5]) == [0, 0]


races = st.lists(
    st.tuples(st.integers(-500, 2_000), st.integers(1, 5_000_000), st.integers(1, 5_000_000)), max_size=60
)
delays = st.lists(st.integers(0, 6_000_000), min_size=1, max_size=20)


@settings(max_examples=200, deadline=None)
@given(races, delays)
def test_loop_and_numpy_always_agree(rows, ds):
    both(rows, ds)


@settings(max_examples=200, deadline=None)
@given(races, delays)
def test_being_slower_never_earns_more(rows, ds):
    ds = sorted(ds)
    curve = both(rows, ds)
    assert all(a >= b for a, b in zip(curve, curve[1:]))


@settings(max_examples=200, deadline=None)
@given(races)
def test_profit_never_exceeds_everything_on_offer(rows):
    on_offer = sum(max(r[0], 0) for r in rows)
    assert 0 <= both(rows, [0])[0] <= on_offer
