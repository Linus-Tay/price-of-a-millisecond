"""Event-file reader (SPEC.md section 5). Verifies the SHA-256 before replay."""

from __future__ import annotations

import hashlib
import json
import struct
from collections.abc import Iterator
from pathlib import Path

import numpy as np

from .generator import RECORD_DTYPE

RECORD = struct.Struct("<qBBHIqq")


def load_bytes(stem: Path) -> bytes:
    stem = Path(stem)
    meta = json.loads(stem.with_suffix(".json").read_text())
    body = stem.with_suffix(".bin").read_bytes()
    digest = hashlib.sha256(body).hexdigest()
    if digest != meta["sha256"]:
        raise ValueError(f"event file hash mismatch: {digest} != {meta['sha256']}")
    return body


def columns(body: bytes) -> tuple[list[int], ...]:
    """Bulk decode: one numpy pass, then plain Python lists (fast to iterate)."""
    rec = np.frombuffer(body, dtype=RECORD_DTYPE)
    return tuple(rec[c].tolist() for c in ("t", "type", "side", "qty", "p1", "p2"))


def iter_records(body: bytes) -> Iterator[tuple[int, int, int, int, int, int]]:
    """Per-record decode with struct (the slow path, kept for experiment E4)."""
    for t, typ, side, _rsv, qty, p1, p2 in RECORD.iter_unpack(body):
        yield t, typ, side, qty, p1, p2
