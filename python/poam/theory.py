"""Closed-form chance of winning the race, and expected profit (SPEC.md section 6)."""

from __future__ import annotations

import math

import numpy as np

from . import config as C


def _norm_cdf(x: np.ndarray) -> np.ndarray:
    return 0.5 * (1.0 + np.vectorize(math.erf)(np.asarray(x, dtype=float) / math.sqrt(2.0)))


def p_beat_rival(delay_ns: np.ndarray, rival_median_ns: float = C.RIVAL_MEDIAN_NS) -> np.ndarray:
    """P(L < R) with R lognormal(ln median, spread^2)."""
    d = np.maximum(np.asarray(delay_ns, dtype=float), 1e-9)
    return 1.0 - _norm_cdf((np.log(d) - math.log(rival_median_ns)) / C.RIVAL_SPREAD)


def p_quote_still_stale(delay_ns: np.ndarray) -> np.ndarray:
    """P(L < D) with D exponential with mean STALE_MEAN_NS."""
    return np.exp(-np.asarray(delay_ns, dtype=float) / C.STALE_MEAN_NS)


def p_win(delay_ns: np.ndarray, rival_median_ns: float = C.RIVAL_MEDIAN_NS) -> np.ndarray:
    return p_beat_rival(delay_ns, rival_median_ns) * p_quote_still_stale(delay_ns)


def expected_profit(delay_ns: np.ndarray, total_edge_cents: int, rival_median_ns: float = C.RIVAL_MEDIAN_NS) -> np.ndarray:
    """Expected day's profit: chance of winning times everything there was to win."""
    return p_win(delay_ns, rival_median_ns) * total_edge_cents
