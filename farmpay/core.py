"""Core domain: cooperative, savings goals, supplier orders, milestone escrow.

Money is tracked in stroops-equivalent integer minor units of XLM
(1 XLM = 10_000_000 stroops) to avoid float errors. Amounts in the
public API are decimal strings of XLM, e.g. "25.5".
"""
from __future__ import annotations

import itertools
import time
from dataclasses import dataclass, field
from decimal import Decimal, InvalidOperation
from enum import Enum

STROOPS = 10_000_000


def to_stroops(amount: str) -> int:
    try:
        d = Decimal(amount)
    except (InvalidOperation, TypeError):
        raise ValueError(f"invalid amount: {amount!r}")
    if d <= 0:
        raise ValueError("amount must be positive")
    stroops = int((d * STROOPS).to_integral_value())
    if stroops <= 0:
        raise ValueError("amount too small")
    return stroops


def to_xlm(stroops: int) -> str:
    return f"{Decimal(stroops) / STROOPS:.7f}".rstrip("0").rstrip(".") or "0"


class OrderStatus(Enum):
    OPEN = "open"                # collecting member contributions
    FUNDED = "funded"            # escrow full, awaiting supplier delivery
    DELIVERED = "delivered"      # supplier marked delivered, awaiting confirm
    RELEASED = "released"        # escrow paid to supplier
    REFUNDED = "refunded"        # escrow returned to members


@dataclass
class Member:
    id: int
    name: str
    stellar_address: str | None = None


@dataclass
class Contribution:
    member_id: int
    stroops: int
    tx_hash: str | None = None
    at: float = field(default_factory=time.time)


@dataclass
class SupplierOrder:
    id: int
    title: str                 # e.g. "50 bags layer feed"
    supplier_name: str
    supplier_address: str | None
    target_stroops: int
    status: OrderStatus = OrderStatus.OPEN
    contributions: list[Contribution] = field(default_factory=list)
    release_tx_hash: str | None = None

    @property
    def raised_stroops(self) -> int:
        return sum(c.stroops for c in self.contributions)

    @property
    def progress_pct(self) -> float:
        return min(100.0, 100.0 * self.raised_stroops / self.target_stroops)


@dataclass
class SavingsGoal:
    id: int
    member_id: int
    title: str                 # e.g. "200 day-old chicks"
    target_stroops: int
    saved_stroops: int = 0

    @property
    def progress_pct(self) -> float:
        return min(100.0, 100.0 * self.saved_stroops / self.target_stroops)


class Cooperative:
    """A poultry/farm cooperative: members save together, fund supplier
    orders into escrow, and release payment only on confirmed delivery."""

    def __init__(self, name: str):
        self.name = name
        self.members: dict[int, Member] = {}
        self.orders: dict[int, SupplierOrder] = {}
        self.goals: dict[int, SavingsGoal] = {}
        self._ids = itertools.count(1)

    # --- members -----------------------------------------------------
    def add_member(self, name: str, stellar_address: str | None = None) -> Member:
        if not name.strip():
            raise ValueError("member name required")
        m = Member(next(self._ids), name.strip(), stellar_address)
        self.members[m.id] = m
        return m

    # --- savings goals ----------------------------------------------
    def add_goal(self, member_id: int, title: str, target_xlm: str) -> SavingsGoal:
        self._member(member_id)
        g = SavingsGoal(next(self._ids), member_id, title, to_stroops(target_xlm))
        self.goals[g.id] = g
        return g

    def save_to_goal(self, goal_id: int, amount_xlm: str) -> SavingsGoal:
        g = self.goals[goal_id]
        g.saved_stroops += to_stroops(amount_xlm)
        return g

    # --- supplier orders / escrow -----------------------------------
    def create_order(self, title: str, supplier_name: str,
                     target_xlm: str, supplier_address: str | None = None) -> SupplierOrder:
        o = SupplierOrder(next(self._ids), title, supplier_name,
                          supplier_address, to_stroops(target_xlm))
        self.orders[o.id] = o
        return o

    def contribute(self, order_id: int, member_id: int, amount_xlm: str,
                   tx_hash: str | None = None) -> SupplierOrder:
        o = self.orders[order_id]
        self._member(member_id)
        if o.status is not OrderStatus.OPEN:
            raise ValueError(f"order {order_id} is {o.status.value}, not open")
        o.contributions.append(Contribution(member_id, to_stroops(amount_xlm), tx_hash))
        if o.raised_stroops >= o.target_stroops:
            o.status = OrderStatus.FUNDED
        return o

    def mark_delivered(self, order_id: int) -> SupplierOrder:
        o = self.orders[order_id]
        if o.status is not OrderStatus.FUNDED:
            raise ValueError("only a funded order can be delivered")
        o.status = OrderStatus.DELIVERED
        return o

    def confirm_and_release(self, order_id: int, tx_hash: str | None = None) -> SupplierOrder:
        """Milestone release: cooperative confirms delivery, escrow pays supplier."""
        o = self.orders[order_id]
        if o.status is not OrderStatus.DELIVERED:
            raise ValueError("delivery must be confirmed before release")
        o.status = OrderStatus.RELEASED
        o.release_tx_hash = tx_hash
        return o

    def refund(self, order_id: int) -> SupplierOrder:
        o = self.orders[order_id]
        if o.status in (OrderStatus.RELEASED, OrderStatus.REFUNDED):
            raise ValueError(f"order already {o.status.value}")
        o.status = OrderStatus.REFUNDED
        return o

    def member_totals(self, member_id: int) -> dict:
        contributed = sum(c.stroops for o in self.orders.values()
                          for c in o.contributions if c.member_id == member_id)
        saved = sum(g.saved_stroops for g in self.goals.values()
                    if g.member_id == member_id)
        return {"contributed_xlm": to_xlm(contributed), "saved_xlm": to_xlm(saved)}

    def summary(self) -> dict:
        return {
            "cooperative": self.name,
            "members": len(self.members),
            "orders": [
                {"id": o.id, "title": o.title, "supplier": o.supplier_name,
                 "target_xlm": to_xlm(o.target_stroops),
                 "raised_xlm": to_xlm(o.raised_stroops),
                 "progress_pct": round(o.progress_pct, 1),
                 "status": o.status.value,
                 "release_tx_hash": o.release_tx_hash}
                for o in self.orders.values()],
            "goals": [
                {"id": g.id, "member_id": g.member_id, "title": g.title,
                 "target_xlm": to_xlm(g.target_stroops),
                 "saved_xlm": to_xlm(g.saved_stroops),
                 "progress_pct": round(g.progress_pct, 1)}
                for g in self.goals.values()],
        }

    def _member(self, member_id: int) -> Member:
        if member_id not in self.members:
            raise ValueError(f"unknown member {member_id}")
        return self.members[member_id]
