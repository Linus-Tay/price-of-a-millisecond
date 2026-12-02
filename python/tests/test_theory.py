"""Closed-form check: the formula and the simulation agree (SPEC.md section 6)."""

import numpy as np
import pytest

from poam import config as C
from poam import theory
from poam.market import generate
from poam.race import profit_curve_numpy, wins


@pytest.fixture(scope="module")
def day():
    return generate()


@pytest.mark.parametrize("delay_ms", [0.05, 0.5, 1.0, 1.5])
def test_win_rate_matches_formula(day, delay_ms):
    d = int(delay_ms * 1e6)
    won, n = wins(day, d)
    p = float(theory.p_win(d))
    standard_error = np.sqrt(p * (1 - p) / n)
    assert abs(won / n - p) < 4 * standard_error + 1e-3


def test_formula_edges():
    assert theory.p_win(0) == pytest.approx(1.0)
    assert theory.p_beat_rival(C.RIVAL_MEDIAN_NS) == pytest.approx(0.5)
    assert theory.p_quote_still_stale(C.STALE_MEAN_NS) == pytest.approx(np.exp(-1))
    assert theory.p_win(1e12) < 1e-9


def test_expected_profit_tracks_simulation(day):
    total = int(day.edge_cents[day.edge_cents > 0].sum())
    d = np.array([100_000, 500_000, 1_000_000], dtype=np.int64)
    sim = profit_curve_numpy(day, d)
    assert np.allclose(sim, theory.expected_profit(d, total), rtol=0.03)
