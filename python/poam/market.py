"""Toy market generator: jump-diffusion fair price, a slow venue and a rival (SPEC.md section 3).

The only module that uses floating point or a library random number generator.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from . import config as C


@dataclass(frozen=True)
class Opportunities:
    """One row per jump. Every field is an int64 array."""

    edge_cents: np.ndarray  # profit if we win the race (<= 0 means not worth taking)
    rival_ns: np.ndarray  # rival's delay for this jump
    stale_ns: np.ndarray  # how long the slow venue's quote stays stale

    def __len__(self) -> int:
        return len(self.edge_cents)


def _ceil_ns(x: np.ndarray) -> np.ndarray:
    return np.maximum(np.ceil(x), 1).astype(np.int64)


def generate(seed: int = C.SEED, day_s: float = C.TRADING_DAY_S) -> Opportunities:
    rng = np.random.default_rng(seed)

    # 1. Jump times: a Poisson process.
    n = int(rng.poisson(C.JUMPS_PER_S * day_s))
    times_s = np.sort(rng.uniform(0.0, day_s, n))
    dt = np.diff(times_s, prepend=0.0)

    # 2. Fair price just before each jump: exact diffusion step plus the earlier jumps.
    sigma = C.SIGMA_ANNUAL / np.sqrt(C.TRADING_DAYS_PER_YEAR * C.TRADING_DAY_S)
    k = np.exp(0.5 * C.JUMP_SIGMA**2) - 1.0
    z = rng.standard_normal(n)
    diffusion = (-0.5 * sigma**2 - C.JUMPS_PER_S * k) * dt + sigma * np.sqrt(dt) * z

    # 3. Jump sizes.
    log_jump = rng.normal(0.0, C.JUMP_SIGMA, n)
    log_before = np.log(C.S0_CENTS) + np.cumsum(diffusion) + np.concatenate(([0.0], np.cumsum(log_jump)[:-1]))
    before = np.rint(np.exp(log_before)).astype(np.int64)  # rint = round half to even
    after = np.rint(np.exp(log_before + log_jump)).astype(np.int64)

    # 4-5. Slow venue lag and rival delay.
    stale_ns = _ceil_ns(rng.exponential(C.STALE_MEAN_NS, n))
    rival_ns = _ceil_ns(rng.lognormal(np.log(C.RIVAL_MEDIAN_NS), C.RIVAL_SPREAD, n))

    edge_cents = (np.abs(after - before) - C.HALF_SPREAD_CENTS) * C.SHARES - C.FEE_CENTS
    return Opportunities(edge_cents.astype(np.int64), rival_ns, stale_ns)


def with_faster_rival(opps: Opportunities, divide_by: int) -> Opportunities:
    """The same jumps, but a rival whose every delay is `divide_by` times shorter
    (for example a rival co-located at the exchange). Integer division, at least 1 ns."""
    return Opportunities(opps.edge_cents, np.maximum(opps.rival_ns // divide_by, 1), opps.stale_ns)
