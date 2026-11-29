"""Venue B limit order book with price-time priority (SPEC.md section 7)."""

from __future__ import annotations

import bisect
from collections import deque
from dataclasses import dataclass

from .model import Side


@dataclass(slots=True)
class Resting:
    order_id: int
    owner: int
    qty: int


@dataclass(slots=True)
class BookFill:
    resting_id: int
    owner: int
    price: int
    qty: int


class OrderBook:
    """Resting orders are kept in a dict of FIFO queues per price, plus a sorted list of
    prices per side, so iteration order never depends on hashing."""

    def __init__(self) -> None:
        self._levels = {Side.BUY: {}, Side.SELL: {}}
        self._prices = {Side.BUY: [], Side.SELL: []}  # ascending

    # --- queries -------------------------------------------------------------
    def best_bid(self) -> tuple[int, int] | None:
        prices = self._prices[Side.BUY]
        if not prices:
            return None
        p = prices[-1]
        return p, sum(r.qty for r in self._levels[Side.BUY][p])

    def best_ask(self) -> tuple[int, int] | None:
        prices = self._prices[Side.SELL]
        if not prices:
            return None
        p = prices[0]
        return p, sum(r.qty for r in self._levels[Side.SELL][p])

    def resting_qty(self) -> int:
        return sum(r.qty for side in self._levels.values() for q in side.values() for r in q)

    # --- mutations -----------------------------------------------------------
    def add(self, order_id: int, owner: int, side: Side, price: int, qty: int) -> None:
        if qty <= 0:
            raise ValueError("resting qty must be > 0")
        opposite = self.best_ask() if side == Side.BUY else self.best_bid()
        if opposite is not None and (
            (side == Side.BUY and price >= opposite[0]) or (side == Side.SELL and price <= opposite[0])
        ):
            raise ValueError("add would cross the book; use match_ioc for aggressive orders")
        levels = self._levels[side]
        if price not in levels:
            levels[price] = deque()
            bisect.insort(self._prices[side], price)
        levels[price].append(Resting(order_id, owner, qty))

    def cancel_owner(self, owner: int) -> int:
        """Cancel every resting order of one owner. Returns the quantity cancelled."""
        cancelled = 0
        for side in (Side.BUY, Side.SELL):
            levels = self._levels[side]
            for price in list(self._prices[side]):
                queue = levels[price]
                kept = deque()
                for r in queue:
                    if r.owner == owner:
                        cancelled += r.qty
                    else:
                        kept.append(r)
                if kept:
                    levels[price] = kept
                else:
                    del levels[price]
                    self._prices[side].remove(price)
        return cancelled

    def match_ioc(self, side: Side, limit: int, qty: int) -> list[BookFill]:
        """Immediate-or-cancel: match against the opposite side up to `limit`, best price
        first, earliest order first. Unfilled quantity is simply dropped."""
        if qty <= 0:
            raise ValueError("order qty must be > 0")
        fills: list[BookFill] = []
        book_side = Side.SELL if side == Side.BUY else Side.BUY
        prices = self._prices[book_side]
        levels = self._levels[book_side]
        remaining = qty
        while remaining > 0 and prices:
            price = prices[0] if side == Side.BUY else prices[-1]
            if (side == Side.BUY and price > limit) or (side == Side.SELL and price < limit):
                break
            queue = levels[price]
            while remaining > 0 and queue:
                resting = queue[0]
                take = min(remaining, resting.qty)
                fills.append(BookFill(resting.order_id, resting.owner, price, take))
                resting.qty -= take
                remaining -= take
                if resting.qty == 0:
                    queue.popleft()
            if not queue:
                del levels[price]
                prices.remove(price)
        return fills

    def is_crossed(self) -> bool:
        bid, ask = self.best_bid(), self.best_ask()
        return bid is not None and ask is not None and bid[0] >= ask[0]
