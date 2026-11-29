"""The four charts. Each function takes plain data and writes one PNG."""

from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib.ticker import FuncFormatter  # noqa: E402

# Reference palette, light mode (fixed order, never cycled).
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
INK, QUIET, GRID, SURFACE = "#191919", "#666666", "#e6e6e6", "#ffffff"

plt.rcParams.update(
    {
        "figure.facecolor": SURFACE,
        "axes.facecolor": SURFACE,
        "axes.edgecolor": GRID,
        "axes.labelcolor": QUIET,
        "axes.titlecolor": INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.8,
        "xtick.color": QUIET,
        "ytick.color": QUIET,
        "font.size": 11,
        "axes.titlesize": 14,
        "axes.titleweight": "bold",
        "axes.titlelocation": "left",
        "legend.frameon": False,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)


def _dollars(x: float, _pos=None) -> str:
    if abs(x) >= 1e6:
        return f"${x / 1e6:g}M"
    if abs(x) >= 1e3:
        return f"${x / 1e3:g}k"
    return f"${x:g}"


def _delay(ns: float, _pos=None) -> str:
    def two_sig(v: float) -> str:
        return f"{float(f'{v:.2g}'):g}"

    if ns >= 1e6:
        return f"{two_sig(ns / 1e6)} ms"
    if ns >= 1e3:
        return f"{two_sig(ns / 1e3)} µs"
    return f"{two_sig(ns)} ns"


def _subtitle(ax, text: str) -> None:
    ax.text(0, 1.02, text, transform=ax.transAxes, color=QUIET, fontsize=10.5, va="bottom")


def profit_vs_delay(delays_ns, simulated_usd, theory_usd, rival_median_ns, out: Path) -> None:
    fig, ax = plt.subplots(figsize=(8, 4.6))
    ms = np.asarray(delays_ns) / 1e6
    ax.plot(ms, theory_usd, color=ORANGE, lw=2, label="Formula (maths box)", zorder=2)
    ax.scatter(ms, simulated_usd, s=28, color=BLUE, edgecolor=SURFACE, linewidth=1, label="Simulation, one trading day", zorder=3)
    ax.axvline(rival_median_ns / 1e6, color=QUIET, lw=1, ls=(0, (4, 4)), zorder=1)
    ax.text(rival_median_ns / 1e6 + 0.05, max(simulated_usd) * 0.93, "rival's typical delay", color=QUIET, fontsize=10)
    ax.set_xlabel("Our delay (milliseconds)")
    ax.set_ylabel("Profit per day")
    ax.yaxis.set_major_formatter(FuncFormatter(_dollars))
    ax.set_xlim(0, ms.max())
    ax.set_ylim(0, max(simulated_usd) * 1.08)
    best = simulated_usd[0]
    at_rival = float(np.interp(rival_median_ns / 1e6, ms, simulated_usd))
    ax.annotate(
        f"At {rival_median_ns / 1e6:g} ms we keep {at_rival / best:.0%} of the best day",
        (rival_median_ns / 1e6, at_rival),
        xytext=(1.35, best * 0.40),
        color=INK,
        fontsize=10.5,
        arrowprops={"arrowstyle": "-", "color": QUIET, "lw": 1},
    )
    ax.legend(loc="upper right")
    ax.set_title("One millisecond late costs most of the day", pad=26)
    _subtitle(ax, "Toy market, profit for one trading day at each delay. Dots: simulation. Line: formula.")
    fig.savefig(out)
    plt.close(fig)


def where_speed_stops(delays_ns, share_of_max, zones_ns, out: Path) -> None:
    """zones_ns = (plateau_end, cliff_end): where less than 5% and more than 95% of the prize is lost."""
    fig, ax = plt.subplots(figsize=(8, 4.6))
    plateau_end, cliff_end = zones_ns
    ax.axvspan(delays_ns[0], plateau_end, color=AQUA, alpha=0.10, lw=0)
    ax.axvspan(cliff_end, delays_ns[-1], color=QUIET, alpha=0.08, lw=0)
    ax.plot(delays_ns, np.asarray(share_of_max) * 100, color=BLUE, lw=2)
    ax.set_xscale("log")
    ax.xaxis.set_major_formatter(FuncFormatter(_delay))
    ax.set_ylim(0, 105)
    ax.set_xlim(delays_ns[0], delays_ns[-1])
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:.0f}%"))
    ax.set_xlabel("Our delay (log scale: each step is 10 times slower)")
    ax.set_ylabel("Share of the best possible profit")
    ax.text(np.sqrt(delays_ns[0] * plateau_end), 50, "Flat: being faster\nhere earns almost\nnothing more", ha="center", color=INK, fontsize=10.5)
    ax.text(plateau_end * 2.4, 25, "The race is\ndecided here", ha="center", color=INK, fontsize=10.5)
    ax.text(np.sqrt(cliff_end * delays_ns[-1]), 50, "Flat again:\nnothing left\nto win", ha="center", color=INK, fontsize=10.5)
    ax.set_title("Speed only matters inside one window", pad=26)
    _subtitle(ax, f"Faster than about {_delay(plateau_end)}, you already keep 95% of the prize. Slower than about {_delay(cliff_end)}, you keep under 5%.")
    fig.savefig(out)
    plt.close(fig)


def python_vs_rust(results: list[dict], job: dict, out: Path) -> None:
    """Dot plot on a log axis (bar lengths mean nothing on a log scale)."""
    fig, ax = plt.subplots(figsize=(8.4, 3.8))
    scale = job["races_checked"]
    med = np.array([r["ns_per_race"] for r in results])
    lo = med - np.array([r["min_ms"] * 1e6 / scale for r in results])
    hi = np.array([r["max_ms"] * 1e6 / scale for r in results]) - med
    y = np.arange(len(results))[::-1]
    colors = [QUIET if r["label"].startswith("Python") else BLUE for r in results]
    ax.errorbar(med, y, xerr=[lo, hi], fmt="none", ecolor=INK, elinewidth=1, capsize=3, zorder=2)
    ax.scatter(med, y, s=90, c=colors, edgecolor=SURFACE, linewidth=1.5, zorder=3)
    for yi, m, h, r in zip(y, med, hi, results):
        ax.text((m + h) * 1.5, yi, f"{m:.2g} ns per race  ({r['median_ms']:,.1f} ms in total)", va="center", color=INK, fontsize=10)
    ax.set_yticks(y, [r["label"] for r in results])
    ax.set_xscale("log")
    ax.set_xlim(min(med) / 3, max(med) * 40)
    ax.set_ylim(-0.6, len(results) - 0.4)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:g} ns"))
    ax.set_xlabel("Average time per race checked (log scale, left is faster)")
    ax.grid(axis="y", visible=False)
    ax.set_title("The algorithm mattered more than the language", pad=26)
    _subtitle(
        ax,
        f"{job['jumps']:,} jumps x {job['delays']} delays = {job['races_checked'] / 1e6:.1f}M race checks. All four give "
        "byte-identical answers. Dot: median run; whiskers: fastest to slowest.",
    )
    fig.savefig(out)
    plt.close(fig)


def aws_cost_vs_profit(setups, profit_month_slow_rival, profit_month_fast_rival, best_month_usd: float, out: Path) -> None:
    """Grouped horizontal bars on a linear axis: share of the best possible month, per setup,
    against two rivals. Each setup's delay and monthly AWS cost sit in its label."""
    names = {
        "far_region": "Singapore region",
        "nearby_region": "Ohio region",
        "same_region_other_az": "Virginia, other zone",
        "same_az": "Virginia, same zone",
        "same_az_cluster_placement_group": "Same zone + placement group",
    }
    fig, ax = plt.subplots(figsize=(8.6, 5.0))
    n = len(setups)
    y = np.arange(n)[::-1]
    h = 0.36
    slow = np.asarray(profit_month_slow_rival) / best_month_usd * 100
    fast = np.asarray(profit_month_fast_rival) / best_month_usd * 100
    ax.barh(y + h / 2, slow, height=h - 0.04, color=BLUE, label="Rival takes about 1 ms")
    ax.barh(y - h / 2, fast, height=h - 0.04, color=ORANGE, label="Rival sits inside the exchange (about 10 µs)")
    for yi, a, b, pa, pb in zip(y, slow, fast, profit_month_slow_rival, profit_month_fast_rival):
        ax.text(a + 1, yi + h / 2, f"{_dollars(round(pa, -3)) if pa >= 1000 else _dollars(round(pa))}", va="center", color=INK, fontsize=9.5)
        ax.text(b + 1, yi - h / 2, f"{_dollars(round(pb, -3)) if pb >= 1000 else _dollars(round(pb))}", va="center", color=INK, fontsize=9.5)
    labels = [f"{names.get(s.name, s.name)}\n{_delay(s.race_delay_ns)} delay, ${s.usd_per_month:,.0f}/month" for s in setups]
    ax.set_yticks(y, labels)
    ax.set_xlim(0, 112)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda v, _p: f"{v:.0f}%"))
    ax.set_xlabel("Toy profit per month, as a share of the best possible month")
    ax.grid(axis="y", visible=False)
    ax.legend(loc="upper right", fontsize=9.5)
    ax.set_title("On AWS, location buys speed for almost nothing", pad=26)
    _subtitle(ax, "Each setup's delay is a round trip (price news in, order out). Labels: toy profit per month.")
    fig.savefig(out)
    plt.close(fig)
