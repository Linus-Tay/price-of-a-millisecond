"""Builds a run from a config and drives it, with or without timing (SPEC.md sections 13-14).

The metrics side of the project lives here: this is the only module that reads
the wall clock, and it does so outside the simulator.
"""

from __future__ import annotations

import asyncio
import time
from array import array
from dataclasses import asdict, dataclass

from .events import columns, iter_records
from .gateway import Gateway
from .latency import LatencyInjector
from .output import canonical_bytes, canonical_hash
from .simulator import Simulator
from .strategy import LatencyArb, SlowCrossover


@dataclass(frozen=True)
class RunConfig:
    strategy: str = "arb"  # "arb" or "slow"
    latency_ns: int = 0
    jitter_ns: int = 0
    latency_seed: int = 42
    theta: int = 2
    delta: int = 0
    order_qty: int = 10
    slow_qty: int = 10
    max_pos: int = 50
    max_orders_per_s: int = 100
    max_loss_pu: int = 1_000_000_000
    fee_pu_per_lot: int = 3_000


@dataclass
class RunResult:
    config: RunConfig
    canonical: bytes
    hash: str
    summary: dict
    sim: Simulator


def build(cfg: RunConfig) -> Simulator:
    if cfg.strategy == "arb":
        strategy = LatencyArb(cfg.theta, cfg.delta, cfg.order_qty)
    elif cfg.strategy == "slow":
        strategy = SlowCrossover(cfg.slow_qty)
    else:
        raise ValueError(f"unknown strategy {cfg.strategy}")
    gateway = Gateway(cfg.max_pos, cfg.max_orders_per_s, cfg.max_loss_pu, cfg.fee_pu_per_lot)
    injector = LatencyInjector(cfg.latency_ns, cfg.jitter_ns, cfg.latency_seed)
    return Simulator(strategy, gateway, injector)


def finish(sim: Simulator, cfg: RunConfig) -> RunResult:
    sim.drain_all()
    g, st = sim.gateway, sim.state
    pnl = g.mark_pnl((sim.view.a_bid + sim.view.a_ask) * 5_000)
    data = canonical_bytes(st.fills, g.cash, g.position, pnl, g.sent, g.rejected, st.b_nofill)
    b_orders = len(st.attempts)
    summary = {
        "config": asdict(cfg),
        "hash": canonical_hash(data),
        "fills": len(st.fills),
        "cash_pu": g.cash,
        "position": g.position,
        "pnl_pu": pnl,
        "pnl_ticks": pnl / 10_000,
        "orders_sent": g.sent,
        "orders_rejected": g.rejected,
        "b_orders": b_orders,
        "b_nofill": st.b_nofill,
        "b_win_rate": (b_orders - st.b_nofill) / b_orders if b_orders else None,
        "killed": g.killed,
    }
    return RunResult(cfg, data, summary["hash"], summary, sim)


def run(body: bytes, cfg: RunConfig) -> RunResult:
    """Untimed run: the correctness path."""
    sim = build(cfg)
    ts, ty, sd, qt, p1, p2 = columns(body)
    drain, on_event = sim.drain_before, sim.on_event
    for i in range(len(ts)):
        t = ts[i]
        drain(t)
        on_event(t, ty[i], sd[i], qt[i], p1[i], p2[i])
    return finish(sim, cfg)


def run_timed(body: bytes, cfg: RunConfig, mode: str = "flat", speedup: float = 1.0, decode: str = "bulk"):
    """One timed replay. Returns (result, latencies_ns, order_flags).

    mode "flat":  events back to back; latency = service time of each event.
    mode "paced": event i is due at T0 + (t_i - t_0) / speedup; latency is measured
                  from the due time, so queueing behind a slow event counts
                  (no coordinated omission).
    mode "async": flat, but each event passes through an asyncio.Queue between a
                  feed task and a strategy task (the sync-vs-async variable).
    decode "bulk" or "struct": how the binary file is decoded (E4 variable).
    """
    if mode == "async":
        return asyncio.run(_run_async(body, cfg))
    sim = build(cfg)
    if decode == "bulk":
        ts, ty, sd, qt, p1, p2 = columns(body)
        records = zip(ts, ty, sd, qt, p1, p2)
        n = len(ts)
    else:
        records = iter_records(body)
        n = len(body) // 32
    lat = array("q", bytes(8 * n))
    flags = bytearray(n)
    clock = time.perf_counter_ns
    drain, on_event = sim.drain_before, sim.on_event
    i = 0
    if mode == "flat":
        for t, typ, side, qty, a, b in records:
            start = clock()
            sent = drain(t) + on_event(t, typ, side, qty, a, b)
            lat[i] = clock() - start
            flags[i] = sent > 0
            i += 1
    elif mode == "paced":
        t0_wall = clock() + 1_000_000
        t_first = None
        for t, typ, side, qty, a, b in records:
            if t_first is None:
                t_first = t
            due = t0_wall + int((t - t_first) / speedup)
            while clock() < due:
                pass
            sent = drain(t) + on_event(t, typ, side, qty, a, b)
            lat[i] = clock() - due
            flags[i] = sent > 0
            i += 1
    else:
        raise ValueError(f"unknown mode {mode}")
    return finish(sim, cfg), lat, flags


async def _run_async(body: bytes, cfg: RunConfig):
    sim = build(cfg)
    ts, ty, sd, qt, p1, p2 = columns(body)
    n = len(ts)
    lat = array("q", bytes(8 * n))
    flags = bytearray(n)
    clock = time.perf_counter_ns
    queue: asyncio.Queue = asyncio.Queue(maxsize=1024)

    async def feed() -> None:
        for i in range(n):
            await queue.put((i, clock()))
        await queue.put(None)

    async def consume() -> None:
        while (item := await queue.get()) is not None:
            i, start = item
            t = ts[i]
            sent = sim.drain_before(t) + sim.on_event(t, ty[i], sd[i], qt[i], p1[i], p2[i])
            lat[i] = clock() - start
            flags[i] = sent > 0

    await asyncio.gather(feed(), consume())
    return finish(sim, cfg), lat, flags
