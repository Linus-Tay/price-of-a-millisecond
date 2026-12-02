"""Rust must give byte-identical answers to Python (skipped if the Rust binary is not built)."""

import numpy as np
import pytest

from poam import config as C
from poam import store
from poam.bench import output_hash, run_rust
from poam.market import generate
from poam.race import profit_curve_numpy


@pytest.mark.skipif(not C.RUST_BIN.exists(), reason="build rust/ first (make rust)")
def test_rust_matches_python(tmp_path):
    o = generate(day_s=1_800)
    store.write(o, tmp_path / "opps")
    delays = np.unique(np.round(np.logspace(0, 7, 200)).astype(np.int64))
    _, rust_profits, rust_hash = run_rust(tmp_path / "opps", delays, reps=1)
    py = profit_curve_numpy(o, delays)
    assert np.array_equal(rust_profits, py)
    assert rust_hash == output_hash(py)
