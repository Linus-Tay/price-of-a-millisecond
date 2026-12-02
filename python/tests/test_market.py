"""Generator: deterministic, integer, and shaped as SPEC.md says."""

import numpy as np

from poam import config as C
from poam.market import generate, with_faster_rival


def test_same_seed_same_market():
    a, b = generate(day_s=600), generate(day_s=600)
    for f in ("edge_cents", "rival_ns", "stale_ns"):
        assert np.array_equal(getattr(a, f), getattr(b, f))


def test_different_seed_different_market():
    assert not np.array_equal(generate(seed=1, day_s=600).rival_ns, generate(seed=2, day_s=600).rival_ns)


def test_everything_is_integer_and_delays_positive():
    o = generate(day_s=600)
    for f in ("edge_cents", "rival_ns", "stale_ns"):
        assert getattr(o, f).dtype == np.int64
    assert o.rival_ns.min() >= 1 and o.stale_ns.min() >= 1


def test_edges_are_whole_cent_moves_less_spread_and_fee():
    o = generate(day_s=600)
    move = (o.edge_cents + C.FEE_CENTS) / C.SHARES + C.HALF_SPREAD_CENTS
    assert np.all(move == np.round(move)) and move.min() >= 0


def test_rough_shape_matches_parameters():
    o = generate()  # a full day
    expected_jumps = C.JUMPS_PER_S * C.TRADING_DAY_S
    assert abs(len(o) - expected_jumps) < 4 * np.sqrt(expected_jumps)
    assert abs(np.median(o.rival_ns) / C.RIVAL_MEDIAN_NS - 1) < 0.05
    assert abs(o.stale_ns.mean() / C.STALE_MEAN_NS - 1) < 0.05


def test_faster_rival_divides_every_delay():
    o = generate(day_s=600)
    f = with_faster_rival(o, 100)
    assert np.all(f.rival_ns == np.maximum(o.rival_ns // 100, 1))
    assert np.array_equal(f.edge_cents, o.edge_cents)
