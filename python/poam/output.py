"""Canonical output and hash (SPEC.md section 12)."""

from __future__ import annotations

import hashlib
import struct

from .model import Fill

FILL = struct.Struct("<QQqqqIBBH")
FOOTER = struct.Struct("<QqqqQQQ")
assert FILL.size == 48 and FOOTER.size == 56


def canonical_bytes(fills: list[Fill], cash: int, position: int, pnl: int, sent: int, rejected: int, b_nofill: int) -> bytes:
    parts = [FILL.pack(f.order_id, f.parent_id, f.t_ns, f.price, f.fee, f.qty, f.venue, f.side, 0) for f in fills]
    parts.append(FOOTER.pack(len(fills), cash, position, pnl, sent, rejected, b_nofill))
    return b"".join(parts)


def canonical_hash(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()
