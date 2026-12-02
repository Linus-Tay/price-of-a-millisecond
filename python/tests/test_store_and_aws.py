"""File format round trip, hash check, and the AWS cost arithmetic."""

import numpy as np
import pytest

from poam import aws, store
from poam.market import generate


def test_round_trip(tmp_path):
    o = generate(day_s=300)
    store.write(o, tmp_path / "opps")
    back = store.read(tmp_path / "opps")
    assert np.array_equal(back.edge_cents, o.edge_cents) and np.array_equal(back.stale_ns, o.stale_ns)
    assert (tmp_path / "opps.bin").stat().st_size == 24 * len(o)


def test_tampered_file_is_refused(tmp_path):
    store.write(generate(day_s=300), tmp_path / "opps")
    raw = bytearray((tmp_path / "opps.bin").read_bytes())
    raw[0] ^= 1
    (tmp_path / "opps.bin").write_bytes(bytes(raw))
    with pytest.raises(ValueError):
        store.read(tmp_path / "opps")


def test_setups_load_slow_to_fast():
    setups = aws.load()
    assert len(setups) >= 3
    assert all(a.one_way_ms > b.one_way_ms for a, b in zip(setups, setups[1:]))
    assert all(s.usd_per_hour > 0 for s in setups)


def test_step_arithmetic_handles_zero_cost():
    slow = aws.Setup("slow", "x", "r", 0.10, 1.0, "")
    fast = aws.Setup("fast", "x", "r", 0.10, 0.5, "")
    (step,) = aws.steps([slow, fast], {"slow": 0, "fast": 100_000})
    assert step.extra_cost_per_month == 0 and step.cost_per_ms == 0
    assert step.extra_profit_per_month == pytest.approx(1_000 * aws.TRADING_DAYS_PER_MONTH)
    assert step.worth_it
