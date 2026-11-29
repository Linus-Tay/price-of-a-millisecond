"""Execution gateway: order IDs, account, risk limits and kill switch (SPEC.md section 10)."""

from __future__ import annotations

from collections import deque

from .model import PU_PER_TICK, Fill, Order, OrderRequest, Side, check_i64


class Gateway:
    def __init__(
        self,
        max_pos: int = 50,
        max_orders_per_s: int = 100,
        max_loss_pu: int = 1_000_000_000,
        fee_pu_per_lot: int = 3_000,
    ) -> None:
        self.max_pos = max_pos
        self.max_orders_per_s = max_orders_per_s
        self.max_loss_pu = max_loss_pu
        self.fee_pu_per_lot = fee_pu_per_lot
        self.next_id = 1
        self.cash = 0
        self.position = 0
        self.inflight_signed = 0
        self.killed = False
        self.sent = 0
        self.rejected = 0
        self._recent: deque[int] = deque()  # send times of non-hedge orders

    @staticmethod
    def _signed(side: Side, qty: int) -> int:
        return qty if side == Side.BUY else -qty

    def mark_pnl(self, a_mid_pu: int) -> int:
        return check_i64(self.cash + self.position * a_mid_pu, "mark pnl")

    def submit(self, req: OrderRequest, now_ns: int, a_mid_pu: int) -> tuple[Order, bool]:
        """Returns the order and whether it was accepted."""
        order = Order(self.next_id, req.parent_id, req.venue, req.side, req.qty, req.limit, req.is_hedge, now_ns)
        self.next_id += 1
        accepted = self._check(order, now_ns, a_mid_pu)
        if accepted:
            self.sent += 1
            self.inflight_signed += self._signed(order.side, order.qty)
            if not order.is_hedge:
                self._recent.append(now_ns)
        else:
            self.rejected += 1
        return order, accepted

    def _check(self, order: Order, now_ns: int, a_mid_pu: int) -> bool:
        if order.qty <= 0:
            return False
        if not self.killed and self.mark_pnl(a_mid_pu) < -self.max_loss_pu:
            self.killed = True
        if order.is_hedge:
            return True
        if self.killed:
            return False
        if abs(self.position + self.inflight_signed + self._signed(order.side, order.qty)) > self.max_pos:
            return False
        while self._recent and self._recent[0] <= now_ns - 1_000_000_000:
            self._recent.popleft()
        return len(self._recent) < self.max_orders_per_s

    def on_done(self, order: Order) -> None:
        """Order finished at the venue (filled or not): it is no longer in flight."""
        self.inflight_signed -= self._signed(order.side, order.qty)

    def on_fill(self, fill: Fill) -> None:
        notional = check_i64(fill.price * fill.qty * PU_PER_TICK, "notional")
        if fill.side == Side.BUY:
            self.cash = check_i64(self.cash - notional - fill.fee, "cash")
            self.position = check_i64(self.position + fill.qty, "position")
        else:
            self.cash = check_i64(self.cash + notional - fill.fee, "cash")
            self.position = check_i64(self.position - fill.qty, "position")
