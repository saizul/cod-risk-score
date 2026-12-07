"""The scoring rules. Each rule adds (or removes) points and records a reason."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path

from .address import MISSING, NO_AREA, NO_DETAIL, PLACEHOLDER, SHORT, AddressInfo, check_address
from .history import CustomerHistory, History
from .phone import PhoneInfo, check_phone, normalize

LOW, MEDIUM, HIGH = "low", "medium", "high"
ACTIONS = {
    LOW: "ship",
    MEDIUM: "call to confirm before shipping",
    HIGH: "ask for advance payment (delivery charge or full) or hold",
}


@dataclass
class Weights:
    """Points per rule. Positive points mean more risk. Tune them for your shop."""

    invalid_phone: int = 45
    suspicious_phone: int = 20
    blocklisted: int = 90
    new_customer: int = 10
    return_rate: int = 55  # multiplied by the customer's return rate (0..1)
    many_returns: int = 15  # 3 or more returns
    cancelled_before: int = 5  # per earlier cancellation, max 3
    trusted_customer: int = -20  # 3+ deliveries and return rate under 10%
    good_history: int = -5  # some deliveries, no returns, not yet trusted
    address_missing: int = 35
    address_placeholder: int = 35
    address_short: int = 15
    address_no_area: int = 15
    address_no_detail: int = 5
    value_vs_average: int = 15  # order above value_ratio x the customer's average
    high_value_new: int = 15  # new customer and order above high_value
    duplicate: int = 20
    value_ratio: float = 3.0
    high_value: Decimal = Decimal("5000")
    duplicate_window_hours: float = 24.0
    medium_from: int = 30
    high_from: int = 60


@dataclass
class Blocklist:
    phones: set[str] = field(default_factory=set)
    names: set[str] = field(default_factory=set)
    address_keywords: set[str] = field(default_factory=set)

    @classmethod
    def load(cls, path: str | Path) -> Blocklist:
        """One entry per line: a phone number, ``name: Some Name`` or ``address: keyword``.
        Lines starting with # are comments."""
        bl = cls()
        for line in Path(path).read_text(encoding="utf-8").splitlines():
            line = line.split("#", 1)[0].strip()
            if not line:
                continue
            key, sep, value = line.partition(":")
            k = key.strip().lower()
            if sep and k in ("name", "address", "phone"):
                value = value.strip()
                if k == "name":
                    bl.names.add(value.lower())
                elif k == "address":
                    bl.address_keywords.add(value.lower())
                else:
                    bl.phones.add(normalize(value) or value)
            else:
                bl.phones.add(normalize(line) or line)
        return bl

    def match(self, phone: str | None, name: str, address: str) -> str | None:
        if phone and phone in self.phones:
            return f"phone {phone} is on the blocklist"
        if name and " ".join(name.lower().split()) in self.names:
            return f"name '{name}' is on the blocklist"
        low = address.lower()
        for kw in self.address_keywords:
            if kw and kw in low:
                return f"address contains blocklisted '{kw}'"
        return None


@dataclass
class Order:
    order_id: str
    phone: str
    address: str = ""
    amount: Decimal | None = None
    name: str = ""
    created_at: datetime | None = None
    extra: dict[str, str] = field(default_factory=dict)


@dataclass(frozen=True)
class Reason:
    code: str
    points: int
    text: str

    def __str__(self) -> str:
        sign = "+" if self.points >= 0 else ""
        return f"{self.text} ({sign}{self.points})"


@dataclass
class RiskResult:
    order: Order
    score: int
    level: str
    reasons: list[Reason]
    phone: PhoneInfo
    address: AddressInfo
    history: CustomerHistory | None

    @property
    def action(self) -> str:
        return ACTIONS[self.level]

    def to_dict(self) -> dict[str, object]:
        return {
            "order_id": self.order.order_id,
            "phone": self.phone.normalized or self.order.phone,
            "operator": self.phone.operator,
            "amount": None if self.order.amount is None else str(self.order.amount),
            "score": self.score,
            "level": self.level,
            "action": self.action,
            "reasons": [{"code": r.code, "points": r.points, "text": r.text} for r in self.reasons],
            "history": self.history.to_dict() if self.history else None,
            "address": {
                "district": self.address.district,
                "area": self.address.area,
                "problems": self.address.problems,
            },
        }


class Scorer:
    def __init__(
        self,
        history: History | None = None,
        blocklist: Blocklist | None = None,
        weights: Weights | None = None,
    ) -> None:
        self.history = history if history is not None else History()
        self.blocklist = blocklist if blocklist is not None else Blocklist()
        self.w = weights or Weights()

    def score(self, order: Order, duplicates: int = 0) -> RiskResult:
        w = self.w
        reasons: list[Reason] = []

        def add(code: str, points: int, text: str) -> None:
            if points:
                reasons.append(Reason(code, points, text))

        phone = check_phone(order.phone)
        if not phone.valid:
            add("invalid_phone", w.invalid_phone, f"invalid phone: {phone.problem}")
        elif phone.suspicious:
            add("suspicious_phone", w.suspicious_phone, f"phone looks made up ({phone.suspicious})")

        blocked = self.blocklist.match(phone.normalized, order.name, order.address)
        if blocked:
            add("blocklist", w.blocklisted, blocked)

        hist = self.history.get(order.phone) if phone.normalized else None
        if hist is None or hist.total == 0:
            if phone.valid:
                add("new_customer", w.new_customer, "no earlier orders from this phone")
        else:
            rate = hist.return_rate
            if rate is not None and hist.returned:
                pts = round(w.return_rate * rate)
                add(
                    "return_history",
                    pts,
                    f"returned {hist.returned} of {hist.completed} shipped orders "
                    f"({rate:.0%} return rate)",
                )
                if hist.returned >= 3:
                    add("many_returns", w.many_returns, f"{hist.returned} returns in history")
            if hist.cancelled:
                n = min(hist.cancelled, 3)
                add(
                    "cancelled_before",
                    w.cancelled_before * n,
                    f"{hist.cancelled} earlier order(s) cancelled",
                )
            if hist.delivered >= 3 and (rate or 0) < 0.1:
                add(
                    "trusted_customer",
                    w.trusted_customer,
                    f"trusted customer: {hist.delivered} delivered, {hist.returned} returned",
                )
            elif hist.delivered and not hist.returned:
                add(
                    "good_history",
                    w.good_history,
                    f"{hist.delivered} earlier order(s) delivered, none returned",
                )

        addr = check_address(order.address)
        texts = {
            MISSING: (w.address_missing, "address is missing"),
            PLACEHOLDER: (w.address_placeholder, f"address looks fake: '{addr.text}'"),
            SHORT: (w.address_short, f"address is very short ({len(addr.text)} characters)"),
            NO_AREA: (w.address_no_area, "address has no recognisable area, thana or district"),
            NO_DETAIL: (w.address_no_detail, "address has no house, road or village detail"),
        }
        for p in addr.problems:
            pts, text = texts[p]
            add("address_" + p, pts, text)

        amount = order.amount
        if amount is not None:
            avg = hist.average_value if hist else None
            if avg and amount > avg * Decimal(str(w.value_ratio)):
                add(
                    "value_vs_average",
                    w.value_vs_average,
                    f"order value {amount} is {amount / avg:.1f}x this customer's average {avg}",
                )
            elif (hist is None or hist.delivered == 0) and amount > w.high_value:
                add(
                    "high_value_new",
                    w.high_value_new,
                    f"order value {amount} above {w.high_value} with no delivered history",
                )

        if duplicates:
            add(
                "duplicate",
                w.duplicate,
                f"{duplicates} other order(s) from this phone within "
                f"{w.duplicate_window_hours:g} hours",
            )

        total = max(0, min(100, sum(r.points for r in reasons)))
        if blocked:
            total = max(total, w.blocklisted)
        level = HIGH if total >= w.high_from else MEDIUM if total >= w.medium_from else LOW
        reasons.sort(key=lambda r: -r.points)
        return RiskResult(order, total, level, reasons, phone, addr, hist)

    def score_all(self, orders: list[Order]) -> list[RiskResult]:
        """Score a batch, counting duplicates from the same phone within the window. An
        order without a timestamp counts as a duplicate of every other same-phone order."""
        window = timedelta(hours=self.w.duplicate_window_hours)
        by_phone: dict[str, list[Order]] = {}
        for o in orders:
            key = normalize(o.phone) or re.sub(r"\D", "", o.phone)
            if key:
                by_phone.setdefault(key, []).append(o)
        results = []
        for o in orders:
            key = normalize(o.phone) or re.sub(r"\D", "", o.phone)
            dup = 0
            for other in by_phone.get(key, []):
                if other is o:
                    continue
                if (
                    o.created_at is None
                    or other.created_at is None
                    or abs(o.created_at - other.created_at) <= window
                ):
                    dup += 1
            results.append(self.score(o, dup))
        return results
