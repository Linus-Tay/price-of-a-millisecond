"""Market simulator and event loop (SPEC.md section 8).

The simulator never reads a clock. A harness (see harness.py) drives it one file
event at a time so that the metrics module can time each step from outside.
"""

from __future__ import annotations

import heapq
from dataclasses import dataclass, field

from .book import OrderBook
from .gateway import Gateway
from .latency import LatencyInjector
from .strategy import Strategy
from .model import EventType, Fill, MarketView, Order, OrderRequest, Side, Venue

MM_OWNER = 1
COMP_OWNER = 2
US_OWNER = 3


@dataclass(slots=True)
class Attempt:
    """One B order we sent, for analysis only (not part of the canonical hash)."""

    order_id: int
    sent_ns: int
    arrival_ns: int
    side: int
    edge_ticks: int
    filled: int = 0


@dataclass
class RunState:
    fills: list[Fill] = field(default_factory=list)
    attempts: list[Attempt] = field(default_factory=list)
    b_nofill: int = 0


class Simulator:
    def __init__(self, strategy: Strategy, gateway: Gateway, injector: LatencyInjector) -> None:
        self.strategy = strategy
        self.gateway = gateway
        self.injector = injector
        self.book = OrderBook()
        self.view = MarketView()
        self.inflight: list[tuple[int, int, Order]] = []  # (arrival, order_id, order)
        self.state = RunState()
        self._next_resting_id = 1
        self._attempt_by_id: dict[int, Attempt] = {}

    # --- helpers -------------------------------------------------------------
    def _a_mid_pu(self) -> int:
        return (self.view.a_bid + self.view.a_ask) * 5_000

    def _refresh_b_view(self) -> None:
        bid = self.book.best_bid()
        ask = self.book.best_ask()
        v = self.view
        v.b_bid, v.b_bid_qty = bid if bid else (0, 0)
        v.b_ask, v.b_ask_qty = ask if ask else (0, 0)

    def _submit_all(self, requests: list[OrderRequest], now_ns: int) -> int:
        """Send strategy requests through the gateway. Rejections are reported back to the
        strategy straight away, which may produce more requests. Returns orders accepted."""
        accepted_count = 0
        work = list(requests)
        while work:
            req = work.pop(0)
            order, accepted = self.gateway.submit(req, now_ns, self._a_mid_pu())
            if not accepted:
                work.extend(self.strategy.on_order_result(order, 0))
                continue
            accepted_count += 1
            order.arrival_ns = now_ns + self.injector.delay()
            heapq.heappush(self.inflight, (order.arrival_ns, order.order_id, order))
            if order.venue == Venue.B:
                edge = (self.view.a_bid - order.limit) if order.side == Side.BUY else (order.limit - self.view.a_ask)
                att = Attempt(order.order_id, now_ns, order.arrival_ns, int(order.side), edge)
                self.state.attempts.append(att)
                self._attempt_by_id[order.order_id] = att
        return accepted_count

    def _market(self, now_ns: int) -> int:
        self.view.now_ns = now_ns
        return self._submit_all(self.strategy.on_market(self.view), now_ns)

    def _record_fill(self, order: Order, t_ns: int, price: int, qty: int) -> None:
        fill = Fill(
            order.order_id, order.parent_id, t_ns, price, self.gateway.fee_pu_per_lot * qty, qty, order.venue, order.side
        )
        self.state.fills.append(fill)
        self.gateway.on_fill(fill)

    # --- our orders arriving -------------------------------------------------
    def _arrive(self, order: Order) -> int:
        now = order.arrival_ns
        self.view.now_ns = now
        filled = 0
        if order.venue == Venue.B:
            for bf in self.book.match_ioc(order.side, order.limit, order.qty):
                self._record_fill(order, now, bf.price, bf.qty)
                filled += bf.qty
            if filled == 0:
                self.state.b_nofill += 1
            self._attempt_by_id.pop(order.order_id).filled = filled
            self._refresh_b_view()
        else:
            price = self.view.a_ask if order.side == Side.BUY else self.view.a_bid
            self._record_fill(order, now, price, order.qty)
            filled = order.qty
        self.gateway.on_done(order)
        sent = self._submit_all(self.strategy.on_order_result(order, filled), now)
        if order.venue == Venue.B:
            sent += self._market(now)
        return sent

    def drain_before(self, t_ns: int) -> int:
        """Process our in-flight orders that arrive strictly before t_ns (file events win ties)."""
        sent = 0
        while self.inflight and self.inflight[0][0] < t_ns:
            _, _, order = heapq.heappop(self.inflight)
            sent += self._arrive(order)
        return sent

    def drain_all(self) -> int:
        sent = 0
        while self.inflight:
            _, _, order = heapq.heappop(self.inflight)
            sent += self._arrive(order)
        return sent

    # --- file events ---------------------------------------------------------
    def on_event(self, t_ns: int, etype: int, side: int, qty: int, p1: int, p2: int) -> int:
        """Process one file event. Returns the number of orders it caused us to send."""
        if etype == EventType.A_QUOTE:
            v = self.view
            v.a_bid, v.a_ask, v.has_a = p1, p2, True
        elif etype == EventType.B_QUOTE:
            self.book.cancel_owner(MM_OWNER)
            self.book.add(self._next_resting_id, MM_OWNER, Side.BUY, p1, qty)
            self.book.add(self._next_resting_id + 1, MM_OWNER, Side.SELL, p2, qty)
            self._next_resting_id += 2
            self._refresh_b_view()
        elif etype == EventType.COMP_ORDER:
            self.book.match_ioc(Side(side), p1, qty)
            self._refresh_b_view()
        else:
            raise ValueError(f"unknown event type {etype}")
        return self._market(t_ns)
