"""Opportunity file: 24-byte little-endian records plus a JSON sidecar with a SHA-256 (SPEC.md section 4)."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

from . import config as C
from .market import Opportunities

RECORD = np.dtype([("edge_cents", "<i8"), ("rival_ns", "<i8"), ("stale_ns", "<i8")])


def write(opps: Opportunities, stem: Path = C.OPPS_STEM) -> str:
    stem.parent.mkdir(parents=True, exist_ok=True)
    rec = np.empty(len(opps), dtype=RECORD)
    rec["edge_cents"], rec["rival_ns"], rec["stale_ns"] = opps.edge_cents, opps.rival_ns, opps.stale_ns
    body = rec.tobytes()
    digest = hashlib.sha256(body).hexdigest()
    stem.with_suffix(".bin").write_bytes(body)
    params = {k: v for k, v in vars(C).items() if k.isupper() and isinstance(v, (int, float))}
    meta = {"records": len(opps), "sha256": digest, "numpy": np.__version__, "params": params}
    stem.with_suffix(".json").write_text(json.dumps(meta, indent=2) + "\n")
    return digest


def read(stem: Path = C.OPPS_STEM) -> Opportunities:
    body = stem.with_suffix(".bin").read_bytes()
    expected = json.loads(stem.with_suffix(".json").read_text())["sha256"]
    if hashlib.sha256(body).hexdigest() != expected:
        raise ValueError(f"{stem}.bin does not match its recorded hash; regenerate it")
    rec = np.frombuffer(body, dtype=RECORD)
    return Opportunities(rec["edge_cents"].copy(), rec["rival_ns"].copy(), rec["stale_ns"].copy())
