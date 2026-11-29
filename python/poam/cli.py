"""Command-line entry point: generate, run, bench."""

from __future__ import annotations

import argparse
import json
import os
import platform
import sys
from dataclasses import fields
from pathlib import Path

import numpy as np

from . import generator
from .events import load_bytes
from .harness import RunConfig, run, run_timed


def _add_run_args(p: argparse.ArgumentParser) -> None:
    p.add_argument("--events", required=True, type=Path, help="event file stem (without .bin/.json)")
    for f in fields(RunConfig):
        flag = "--" + f.name.replace("_", "-")
        p.add_argument(flag, type=type(f.default), default=f.default)
    p.add_argument("--out", type=Path, default=None)


def _cfg(a: argparse.Namespace) -> RunConfig:
    return RunConfig(**{f.name: getattr(a, f.name) for f in fields(RunConfig)})


def host_info() -> dict:
    info = {"python": sys.version.split()[0], "platform": platform.platform(), "cpus": os.cpu_count()}
    try:
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                info["cpu"] = line.split(":", 1)[1].strip()
                break
        info["affinity"] = sorted(os.sched_getaffinity(0))
    except (OSError, AttributeError):
        pass
    return info


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="poam")
    sub = ap.add_subparsers(dest="cmd", required=True)

    g = sub.add_parser("generate", help="generate a seeded event stream")
    for f in fields(generator.GenParams):
        g.add_argument("--" + f.name.replace("_", "-"), type=type(f.default), default=f.default)
    g.add_argument("--out", type=Path, required=True)

    r = sub.add_parser("run", help="replay once and print the canonical hash")
    _add_run_args(r)

    b = sub.add_parser("bench", help="timed replays; writes raw latencies")
    _add_run_args(b)
    b.add_argument("--mode", choices=["flat", "paced", "async"], default="flat")
    b.add_argument("--speedup", type=float, default=1.0)
    b.add_argument("--decode", choices=["bulk", "struct"], default="bulk")
    b.add_argument("--reps", type=int, default=30)
    b.add_argument("--warmup", type=int, default=1)

    a = ap.parse_args(argv)
    if a.cmd == "generate":
        params = generator.GenParams(**{f.name: getattr(a, f.name) for f in fields(generator.GenParams)})
        meta = generator.write(generator.generate(params), params, a.out)
        print(json.dumps({k: meta[k] for k in ("records", "counts", "sha256")}))
        return 0

    body = load_bytes(a.events)
    cfg = _cfg(a)
    if a.cmd == "run":
        res = run(body, cfg)
        if a.out:
            a.out.mkdir(parents=True, exist_ok=True)
            (a.out / "summary.json").write_text(json.dumps(res.summary, indent=2) + "\n")
            (a.out / "canonical.bin").write_bytes(res.canonical)
            att = res.sim.state.attempts
            np.savetxt(
                a.out / "attempts.csv",
                np.array([[x.order_id, x.sent_ns, x.arrival_ns, x.side, x.edge_ticks, x.filled] for x in att], dtype=np.int64).reshape(-1, 6),
                fmt="%d", delimiter=",", header="order_id,sent_ns,arrival_ns,side,edge_ticks,filled", comments="",
            )
        print(json.dumps(res.summary))
        return 0

    # bench
    hashes = set()
    lats = []
    flags = None
    for rep in range(a.warmup + a.reps):
        res, lat, fl = run_timed(body, cfg, a.mode, a.speedup, a.decode)
        hashes.add(res.hash)
        if rep >= a.warmup:
            lats.append(np.frombuffer(lat, dtype=np.int64))
            flags = np.frombuffer(bytes(fl), dtype=np.uint8)
    if len(hashes) != 1:
        raise RuntimeError("non-deterministic result across replays")
    if a.out:
        a.out.mkdir(parents=True, exist_ok=True)
        np.stack(lats).astype("<i8").tofile(a.out / "latency.bin")
        flags.astype("u1").tofile(a.out / "flags.bin")
        meta = {
            "language": "python",
            "impl": f"python-{a.decode}" + ("" if a.mode != "async" else "-async"),
            "mode": a.mode,
            "speedup": a.speedup,
            "reps": a.reps,
            "events": int(len(flags)),
            "hash": hashes.pop(),
            "config": res.summary["config"],
            "host": host_info(),
        }
        (a.out / "bench.json").write_text(json.dumps(meta, indent=2) + "\n")
    print(f"done: {a.reps} reps")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
