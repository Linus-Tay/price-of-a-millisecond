"""Times the hot loop in plain Python, NumPy and Rust on the same job (chart 3).

Also the correctness gate: all three must return byte-identical profit arrays.
Speed numbers only count if they do.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

import numpy as np

from . import config as C
from .market import Opportunities
from .race import profit_curve_loop, profit_curve_numpy


def bench_delays() -> np.ndarray:
    """The benchmark job: every delay from 1 ns to 100 ms on a log scale (837 values)."""
    return np.unique(np.round(np.logspace(0, 8, 1000)).astype(np.int64))


def output_hash(profits) -> str:
    return hashlib.sha256(np.asarray(profits, dtype="<i8").tobytes()).hexdigest()


def _time(fn, reps: int) -> tuple[list[int], object]:
    fn()  # warm-up
    times, result = [], None
    for _ in range(reps):
        start = time.perf_counter_ns()
        result = fn()
        times.append(time.perf_counter_ns() - start)
    return times, result


def run_rust(stem: Path, delays: np.ndarray, reps: int) -> tuple[dict, np.ndarray, str]:
    """Runs both Rust versions. Returns ({"loop": timings, "sorted": timings}, profits, output hash).
    The Rust binary itself checks that its two versions agree."""
    with tempfile.TemporaryDirectory() as tmp:
        delays_path, out_path = Path(tmp) / "delays.bin", Path(tmp) / "out.bin"
        delays.astype("<i8").tofile(delays_path)
        cmd = [str(C.RUST_BIN), str(stem), str(delays_path), str(out_path), str(reps + 1)]
        report = json.loads(subprocess.check_output(cmd, text=True))
        profits = np.fromfile(out_path, dtype="<i8")
    timings = {"loop": report["timings_ns"][1:], "sorted": report["sorted_timings_ns"][1:]}  # first rep is the warm-up
    return timings, profits, report["output_sha256"]


def host() -> dict:
    info = {"python": platform.python_version(), "numpy": np.__version__, "platform": platform.platform(), "cpus": os.cpu_count()}
    try:
        info["cpu"] = next(l.split(":", 1)[1].strip() for l in Path("/proc/cpuinfo").read_text().splitlines() if l.startswith("model name"))
        info["rustc"] = subprocess.check_output(["rustc", "--version"], text=True).strip()
    except (OSError, StopIteration, subprocess.CalledProcessError):
        pass
    return info


def run(opps: Opportunities, stem: Path = C.OPPS_STEM, reps_slow: int = 5, reps_fast: int = 50) -> dict:
    delays = bench_delays()
    edge, rival, stale, dl = opps.edge_cents.tolist(), opps.rival_ns.tolist(), opps.stale_ns.tolist(), delays.tolist()

    loop_t, loop_out = _time(lambda: profit_curve_loop(edge, rival, stale, dl), reps_slow)
    np_t, np_out = _time(lambda: profit_curve_numpy(opps, delays), reps_fast)
    rust_t, rust_out, rust_hash = run_rust(stem, delays, reps_fast)

    hashes = {"python_loop": output_hash(loop_out), "python_numpy": output_hash(np_out), "rust": rust_hash}
    identical = len(set(hashes.values())) == 1 and output_hash(rust_out) == rust_hash
    if not identical:
        raise RuntimeError(f"implementations disagree, speed numbers do not count: {hashes}")

    races = len(opps) * len(delays)

    def summary(times: list[int], label: str, how: str) -> dict:
        return {
            "label": label,
            "how": how,
            "reps": len(times),
            "median_ms": statistics.median(times) / 1e6,
            "min_ms": min(times) / 1e6,
            "max_ms": max(times) / 1e6,
            "ns_per_race": statistics.median(times) / races,
        }

    return {
        "job": {"jumps": len(opps), "delays": len(delays), "races_checked": races},
        "identical_output": identical,
        "output_sha256": hashes["rust"],
        "results": [
            summary(loop_t, "Python, simple loop", "plain for-loops, the readable reference"),
            summary(rust_t["loop"], "Rust, simple loop", "the same loop, compiled"),
            summary(np_t, "Python + NumPy, smarter algorithm", "sort once, then one lookup per delay"),
            summary(rust_t["sorted"], "Rust, smarter algorithm", "the same smarter algorithm, compiled"),
        ],
        "host": host(),
    }
