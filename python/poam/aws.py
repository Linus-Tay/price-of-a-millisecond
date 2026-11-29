"""AWS setups against the toy's profit (chart 4).

Reads research/aws_setups.csv (sourced prices and delays, see research/README.md)
and works out, for each step to a faster setup, what the extra speed costs and
what it earns.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from . import config as C

HOURS_PER_MONTH = 730  # AWS's own convention for monthly estimates
TRADING_DAYS_PER_MONTH = C.TRADING_DAYS_PER_YEAR / 12  # 21


@dataclass(frozen=True)
class Setup:
    name: str
    instance_type: str
    region: str
    usd_per_hour: float
    one_way_ms: float
    note: str

    @property
    def usd_per_month(self) -> float:
        return self.usd_per_hour * HOURS_PER_MONTH

    @property
    def race_delay_ns(self) -> int:
        """Our delay L in the race: the price news travels to us, then our order travels
        back. That is two one-way trips. Our own code's time is left out because it is
        nanoseconds (chart 3)."""
        return round(2 * self.one_way_ms * 1_000_000)

    @property
    def race_delay_ms(self) -> float:
        return 2 * self.one_way_ms


@dataclass(frozen=True)
class Step:
    """Moving from one setup to the next, faster one."""

    slower: Setup
    faster: Setup
    ms_saved: float  # of race delay (round trip)
    extra_cost_per_month: float
    extra_profit_per_month: float

    @property
    def cost_per_ms(self) -> float:
        return self.extra_cost_per_month / self.ms_saved

    @property
    def profit_per_ms(self) -> float:
        return self.extra_profit_per_month / self.ms_saved

    @property
    def worth_it(self) -> bool:
        return bool(self.extra_profit_per_month > self.extra_cost_per_month)


def load(path: Path = C.AWS_CSV) -> list[Setup]:
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    setups = [
        Setup(r["setup"], r["instance_type"], r["region"], float(r["usd_per_hour"]), float(r["one_way_latency_ms"]), r["latency_note"])
        for r in rows
    ]
    return sorted(setups, key=lambda s: -s.one_way_ms)  # slow to fast


def monthly_profit_usd(day_profit_cents: float) -> float:
    return day_profit_cents / 100 * TRADING_DAYS_PER_MONTH


def steps(setups: list[Setup], day_profit_cents_at: dict[str, float]) -> list[Step]:
    """day_profit_cents_at maps setup name to the simulated profit for one day at its delay."""
    out = []
    for slow, fast in zip(setups, setups[1:]):
        out.append(
            Step(
                slow,
                fast,
                slow.race_delay_ms - fast.race_delay_ms,
                fast.usd_per_month - slow.usd_per_month,
                monthly_profit_usd(day_profit_cents_at[fast.name]) - monthly_profit_usd(day_profit_cents_at[slow.name]),
            )
        )
    return out
