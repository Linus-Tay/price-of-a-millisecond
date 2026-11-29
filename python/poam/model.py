"""Shared enums, records and integer limits (SPEC.md sections 3 and 5)."""

from __future__ import annotations

from dataclasses import dataclass
from enum import IntEnum

I64_MIN = -(2**63)
I64_MAX = 2**63 - 1
PU_PER_TICK = 10_000


def check_i64(value: int, what: str) -> int:
    """Python ints never overflow, so we enforce the i64 range the other languages have."""
    if not I64_MIN <= value <= I64_MAX:
        raise OverflowError(f"{what} overflowed i64: {value}")
    return value


class EventType(IntEnum):
    A_QUOTE = 1
    B_QUOTE = 2
    COMP_ORDER = 3


class Side(IntEnum):
    NONE = 0
    BUY = 1
    SELL = 2


class Venue(IntEnum):
    A = 1
    B = 2


@dataclass(slots=True)
class OrderRequest:
    """What a strategy asks for. The gateway turns it into an Order."""

    venue: Venue
    side: Side
    qty: int
    limit: int  # ticks; ignored for venue A
    is_hedge: bool = False
    parent_id: int = 0


@dataclass(slots=True)
class Order:
    order_id: int
    parent_id: int
    venue: Venue
    side: Side
    qty: int
    limit: int
    is_hedge: bool
    sent_ns: int
    arrival_ns: int = 0


@dataclass(slots=True)
class Fill:
    order_id: int
    parent_id: int
    t_ns: int
    price: int
    fee: int
    qty: int
    venue: Venue
    side: Side


@dataclass(slots=True)
class MarketView:
    """What the strategy sees: both venues' top of book."""

    a_bid: int = 0
    a_ask: int = 0
    b_bid: int = 0
    b_bid_qty: int = 0
    b_ask: int = 0
    b_ask_qty: int = 0
    has_a: bool = False
    now_ns: int = 0
