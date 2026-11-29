"""Seeded event-stream generator (SPEC.md sections 5 and 6).

The only module that uses floating point or a library RNG. It runs once and
writes a file that every implementation replays.
"""

from __future__ import annotations

import hashlib
import json
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

from .model import EventType, Side

RECORD_DTYPE = np.dtype(
    [("t", "<i8"), ("type", "u1"), ("side", "u1"), ("rsv", "<u2"), ("qty", "<u4"), ("p1", "<i8"), ("p2", "<i8")]
)
assert RECORD_DTYPE.itemsize == 32

SECONDS_PER_YEAR = 252 * 6.5 * 3600


@dataclass(frozen=True)
class GenParams:
    seed: int = 20261129
    duration_s: float = 3600.0
    s0: float = 100.0
    tick: float = 0.01
    sigma_annual: float = 0.30
    a_rate_hz: float = 500.0
    jump_rate_hz: float = 2.0
    mu_j: float = 0.0
    sigma_j: float = 0.0005
    h_a: int = 1
    h_b: int = 1
    b_lag_mean_ns: float = 1_000_000.0
    b_size: int = 10
    comp_theta: int = 2
    comp_median_ns: float = 100_000.0
    comp_sigma: float = 1.0


def _ceil_ns(x: np.ndarray) -> np.ndarray:
    return np.maximum(np.ceil(x), 1).astype(np.int64)


def generate(p: GenParams) -> np.ndarray:
    rng = np.random.default_rng(p.seed)

    # Venue A update times: Poisson process.
    n_guess = int(p.a_rate_hz * p.duration_s * 1.2) + 1000
    gaps = _ceil_ns(rng.exponential(1e9 / p.a_rate_hz, n_guess))
    t_a = np.cumsum(gaps)
    keep = t_a <= int(p.duration_s * 1e9)
    t_a, gaps = t_a[keep], gaps[keep]
    n = len(t_a)

    # Fair value: exact Merton jump-diffusion step between updates.
    dt = gaps / 1e9
    sigma = p.sigma_annual / np.sqrt(SECONDS_PER_YEAR)
    k = np.exp(p.mu_j + 0.5 * p.sigma_j**2) - 1.0
    z = rng.standard_normal(n)
    n_jumps = rng.poisson(p.jump_rate_hz * dt)
    y = rng.normal(p.mu_j, p.sigma_j, int(n_jumps.sum()))
    jump_sum = np.bincount(np.repeat(np.arange(n), n_jumps), weights=y, minlength=n)
    dlog = (-0.5 * sigma**2 - p.jump_rate_hz * k) * dt + sigma * np.sqrt(dt) * z + jump_sum
    s = p.s0 * np.exp(np.cumsum(dlog))
    mid_a = np.rint(s / p.tick).astype(np.int64)  # round half to even

    # Venue B: lagged refreshes, never moving backwards.
    changed = np.ones(n, dtype=bool)
    changed[1:] = mid_a[1:] != mid_a[:-1]
    src = np.flatnonzero(changed)
    lag = _ceil_ns(rng.exponential(p.b_lag_mean_ns, len(src)))
    fire = t_a[src] + lag
    order = np.lexsort((src, fire))
    fire, src = fire[order], src[order]
    applied = src > np.concatenate(([-1], np.maximum.accumulate(src)[:-1]))
    t_b, mid_b = fire[applied], mid_a[src[applied]]

    # Competitor: fires once per B quote side when A crosses it by comp_theta.
    a_bid, a_ask = mid_a - p.h_a, mid_a + p.h_a
    b_bid_all, b_ask_all = mid_b - p.h_b, mid_b + p.h_b
    b_idx = np.searchsorted(t_b, t_a, side="left") - 1  # last refresh strictly before t
    has_b = b_idx >= 0
    bi = np.where(has_b, b_idx, 0)
    comp_t, comp_side, comp_px = [], [], []
    for side, cond, px in (
        (Side.BUY, has_b & (a_bid - b_ask_all[bi] >= p.comp_theta), b_ask_all),
        (Side.SELL, has_b & (b_bid_all[bi] - a_ask >= p.comp_theta), b_bid_all),
    ):
        idx = np.flatnonzero(cond)
        _, first = np.unique(b_idx[idx], return_index=True)
        idx = idx[first]
        comp_t.append(t_a[idx])
        comp_side.append(np.full(len(idx), int(side)))
        comp_px.append(px[b_idx[idx]])
    c_t = np.concatenate(comp_t)
    c_order = np.argsort(c_t, kind="stable")
    c_t = c_t[c_order]
    c_side = np.concatenate(comp_side)[c_order]
    c_px = np.concatenate(comp_px)[c_order]
    l_c = _ceil_ns(rng.lognormal(np.log(p.comp_median_ns), p.comp_sigma, len(c_t)))
    c_t = c_t + l_c

    # Merge into one record array sorted by (t, type, generation order).
    rec = np.zeros(n + len(t_b) + len(c_t), dtype=RECORD_DTYPE)
    gen = np.concatenate([np.arange(n), np.arange(len(t_b)), np.arange(len(c_t))])
    rec["t"] = np.concatenate([t_a, t_b, c_t])
    rec["type"] = np.concatenate(
        [np.full(n, EventType.A_QUOTE), np.full(len(t_b), EventType.B_QUOTE), np.full(len(c_t), EventType.COMP_ORDER)]
    )
    rec["side"] = np.concatenate([np.zeros(n + len(t_b)), c_side])
    rec["qty"] = np.concatenate([np.zeros(n), np.full(len(t_b), p.b_size), np.full(len(c_t), p.b_size)])
    rec["p1"] = np.concatenate([a_bid, b_bid_all, c_px])
    rec["p2"] = np.concatenate([a_ask, b_ask_all, np.zeros(len(c_t))])
    return rec[np.lexsort((gen, rec["type"], rec["t"]))]


def write(rec: np.ndarray, params: GenParams, out_stem: Path) -> dict:
    out_stem.parent.mkdir(parents=True, exist_ok=True)
    body = rec.tobytes()
    bin_path = out_stem.with_suffix(".bin")
    bin_path.write_bytes(body)
    counts = {t.name: int((rec["type"] == t).sum()) for t in EventType}
    meta = {
        "file": bin_path.name,
        "records": len(rec),
        "counts": counts,
        "sha256": hashlib.sha256(body).hexdigest(),
        "numpy_version": np.__version__,
        "params": asdict(params),
    }
    out_stem.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
    return meta
