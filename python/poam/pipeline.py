"""One command, end to end: generate, simulate, check, benchmark, chart (SPEC.md section 8)."""

from __future__ import annotations

import json
import sys

import numpy as np

from . import aws, bench, charts, market, store, theory
from . import config as C
from .race import profit_curve_loop, profit_curve_numpy, wins

CO_LOCATED_DIVISOR = 100  # chart 4's second rival: every delay 100x shorter (1 ms -> 10 us)


def _say(msg: str) -> None:
    print(msg, flush=True)


def generate() -> None:
    digest = store.write(market.generate())
    _say(f"generated {C.OPPS_STEM}.bin  sha256={digest[:16]}...")


def analyse(skip_bench: bool = False) -> dict:
    opps = store.read()
    worth = opps.edge_cents > 0
    total_edge = int(opps.edge_cents[worth].sum())
    out = C.RESULTS_DIR
    out.mkdir(parents=True, exist_ok=True)

    # Chart 1: profit vs delay, simulation (reference loop) against the formula.
    d1 = np.arange(0, 5_000_001, 100_000, dtype=np.int64)
    sim1 = np.array(profit_curve_loop(opps.edge_cents.tolist(), opps.rival_ns.tolist(), opps.stale_ns.tolist(), d1.tolist()))
    assert np.array_equal(sim1, profit_curve_numpy(opps, d1)), "loop and NumPy disagree"
    th1 = theory.expected_profit(d1, total_edge)
    charts.profit_vs_delay(d1, sim1 / 100, th1 / 100, C.RIVAL_MEDIAN_NS, out / "chart1_profit_vs_delay.png")

    # Closed-form check: win rate in the simulation against P(win | L).
    check = []
    for d in (10_000, 100_000, 500_000, 1_000_000, 2_000_000, 3_000_000):
        won, n = wins(opps, d)
        check.append({"delay_ms": d / 1e6, "simulated_win_rate": won / n, "formula_win_rate": float(theory.p_win(d)), "races": n})

    # Chart 2: where speed stops mattering.
    d2 = np.unique(np.round(np.logspace(3, 8, 400)).astype(np.int64))  # 1 us to 100 ms
    share = profit_curve_numpy(opps, d2) / profit_curve_numpy(opps, np.array([0]))[0]
    plateau_end = int(d2[share >= 0.95].max())
    cliff_end = int(d2[share <= 0.05].min())
    charts.where_speed_stops(d2, share, (plateau_end, cliff_end), out / "chart2_where_speed_stops.png")

    # Chart 4: AWS setups.
    setups = aws.load()
    fast_rival = market.with_faster_rival(opps, CO_LOCATED_DIVISOR)
    d4 = np.unique(np.round(np.logspace(3.5, 8.3, 400)).astype(np.int64))
    sd = np.array([s.delay_ns for s in setups], dtype=np.int64)
    day_slow, day_fast = profit_curve_numpy(opps, sd), profit_curve_numpy(fast_rival, sd)
    month = aws.monthly_profit_usd
    charts.aws_cost_vs_profit(
        d4,
        month(profit_curve_numpy(opps, d4)),
        month(profit_curve_numpy(fast_rival, d4)),
        setups,
        month(day_slow),
        month(day_fast),
        out / "chart4_aws_cost_vs_profit.png",
    )
    setup_rows = [
        {
            "setup": s.name,
            "instance": s.instance_type,
            "one_way_ms": s.one_way_ms,
            "usd_per_month": round(s.usd_per_month, 2),
            "profit_per_month_rival_1ms": round(float(month(a)), 2),
            "profit_per_month_rival_10us": round(float(month(b)), 2),
        }
        for s, a, b in zip(setups, day_slow, day_fast)
    ]
    step_rows = [
        {
            "from": st.slower.name,
            "to": st.faster.name,
            "ms_saved": round(st.ms_saved, 4),
            "extra_cost_per_month": round(st.extra_cost_per_month, 2),
            "extra_profit_per_month": round(st.extra_profit_per_month, 2),
            "cost_per_ms_saved": round(st.cost_per_ms, 2),
            "profit_per_ms_saved": round(st.profit_per_ms, 2),
            "worth_it": st.worth_it,
        }
        for st in aws.steps(setups, dict(zip([s.name for s in setups], day_slow)))
    ]

    summary = {
        "market": {
            "jumps": len(opps),
            "worth_taking": int(worth.sum()),
            "avg_edge_usd": total_edge / worth.sum() / 100,
            "best_day_usd": total_edge / 100,
            "input_sha256": json.loads(C.OPPS_STEM.with_suffix(".json").read_text())["sha256"],
        },
        "chart1": {
            f"{d / 1e6:g}ms": {"simulated_usd": int(s) / 100, "formula_usd": round(float(t) / 100, 2)}
            for d, s, t in zip(d1, sim1, th1)
            if d % 500_000 == 0
        },
        "closed_form_check": check,
        "chart2": {"plateau_end_ns": plateau_end, "cliff_end_ns": cliff_end},
        "chart4": {"setups": setup_rows, "steps_rival_1ms": step_rows},
    }

    # Chart 3: Python vs Rust (also the byte-identical correctness gate).
    if not skip_bench:
        b = bench.run(opps)
        charts.python_vs_rust(b["results"], b["job"], out / "chart3_python_vs_rust.png")
        summary["chart3"] = b

    (out / "summary.json").write_text(json.dumps(summary, indent=2) + "\n")
    _say(f"wrote charts and {out / 'summary.json'}")
    return summary


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    cmd = args[0] if args else "all"
    if cmd in ("generate", "all"):
        generate()
    if cmd in ("analyse", "all"):
        analyse(skip_bench="--no-bench" in args)
    return 0
