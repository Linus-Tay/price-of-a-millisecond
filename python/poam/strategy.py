"""Strategies (SPEC.md section 9). Pure: no clock, no I/O."""

from __future__ import annotations

from collections import deque
from typing import Protocol

from .model import MarketView, Order, OrderRequest, Side, Venue


class Strategy(Protocol):
    def on_market(self, view: MarketView) -> list[OrderRequest]: ...

    def on_order_result(self, order: Order, filled: int) -> list[OrderRequest]: ...


class LatencyArb:
    """Buy B's stale ask when A's bid is at least `theta` ticks above it (and the
    mirror image), then hedge the fill on A."""

    def __init__(self, theta: int = 2, delta: int = 0, order_qty: int = 10) -> None:
        self.theta = theta
        self.delta = delta
        self.order_qty = order_qty
        self.pending_buy = False
        self.pending_sell = False

    def on_market(self, v: MarketView) -> list[OrderRequest]:
        if not v.has_a:
            return []
        out: list[OrderRequest] = []
        if not self.pending_buy and v.b_ask_qty > 0 and v.a_bid - v.b_ask >= self.theta:
            out.append(OrderRequest(Venue.B, Side.BUY, self.order_qty, v.b_ask + self.delta))
            self.pending_buy = True
        if not self.pending_sell and v.b_bid_qty > 0 and v.b_bid - v.a_ask >= self.theta:
            out.append(OrderRequest(Venue.B, Side.SELL, self.order_qty, v.b_bid - self.delta))
            self.pending_sell = True
        return out

    def on_order_result(self, order: Order, filled: int) -> list[OrderRequest]:
        if order.venue != Venue.B:
            return []
        if order.side == Side.BUY:
            self.pending_buy = False
        else:
            self.pending_sell = False
        if filled <= 0:
            return []
        hedge_side = Side.SELL if order.side == Side.BUY else Side.BUY
        return [OrderRequest(Venue.A, hedge_side, filled, 0, is_hedge=True, parent_id=order.order_id)]


class SlowCrossover:
    """Control strategy: 10-vs-50 sample moving-average crossover on A's mid, sampled
    every 100 ms of simulated time. Insensitive to latency by design."""

    SAMPLE_NS = 100_000_000
    FAST = 10
    SLOW = 50

    def __init__(self, qty: int = 10) -> None:
        self.qty = qty
        self.next_sample_ns = 0
        self.window: deque[int] = deque(maxlen=self.SLOW)
        self.committed = 0  # position plus in-flight, as this strategy believes it
        self.target = 0

    def on_market(self, v: MarketView) -> list[OrderRequest]:
        if not v.has_a or v.now_ns < self.next_sample_ns:
            return []
        self.next_sample_ns = (v.now_ns // self.SAMPLE_NS + 1) * self.SAMPLE_NS
        self.window.append(v.a_bid + v.a_ask)  # 2 x mid; the factor cancels in the comparison
        if len(self.window) < self.SLOW:
            return []
        fast_sum = sum(list(self.window)[-self.FAST :])
        slow_sum = sum(self.window)
        if fast_sum * self.SLOW > slow_sum * self.FAST:
            self.target = self.qty
        elif fast_sum * self.SLOW < slow_sum * self.FAST:
            self.target = -self.qty
        diff = self.target - self.committed
        if diff == 0:
            return []
        self.committed += diff
        side = Side.BUY if diff > 0 else Side.SELL
        return [OrderRequest(Venue.A, side, abs(diff), 0)]

    def on_order_result(self, order: Order, filled: int) -> list[OrderRequest]:
        unfilled = order.qty - filled
        if unfilled:
            self.committed -= unfilled if order.side == Side.BUY else -unfilled
        return []
