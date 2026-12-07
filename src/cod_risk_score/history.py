"""Customer history built from a CSV of past orders."""

from __future__ import annotations

from dataclasses import dataclass, field
from decimal import Decimal

from .phone import normalize

DELIVERED, RETURNED, CANCELLED, OTHER = "delivered", "returned", "cancelled", "other"

_STATUS = {
    DELIVERED: {
        "delivered", "complete", "completed", "success", "successful", "paid", "done",
        "partial_delivered", "partially delivered", "partial delivery",
    },
    RETURNED: {
        "returned", "return", "rto", "return to origin", "refused", "rejected",
        "failed", "failed delivery", "delivery failed", "undelivered", "not received",
        "customer refused", "paid_return", "return_pending", "returned to merchant",
    },
    CANCELLED: {"cancelled", "canceled", "cancel", "fake", "spam", "hold cancelled"},
}  # fmt: skip


def normalize_status(value: str) -> str:
    v = " ".join((value or "").strip().lower().replace("-", " ").split())
    for key, words in _STATUS.items():
        if v in words or v.replace(" ", "_") in words:
            return key
    return OTHER


@dataclass
class CustomerHistory:
    phone: str
    delivered: int = 0
    returned: int = 0
    cancelled: int = 0
    other: int = 0
    delivered_value: Decimal = field(default_factory=Decimal)

    @property
    def total(self) -> int:
        return self.delivered + self.returned + self.cancelled + self.other

    @property
    def completed(self) -> int:
        """Orders that reached the customer's door (delivered or returned)."""
        return self.delivered + self.returned

    @property
    def return_rate(self) -> float | None:
        return self.returned / self.completed if self.completed else None

    @property
    def average_value(self) -> Decimal | None:
        if not self.delivered or not self.delivered_value:
            return None
        return (self.delivered_value / self.delivered).quantize(Decimal("0.01"))

    def to_dict(self) -> dict[str, object]:
        return {
            "delivered": self.delivered,
            "returned": self.returned,
            "cancelled": self.cancelled,
            "total": self.total,
            "return_rate": None if self.return_rate is None else round(self.return_rate, 3),
            "average_value": None if self.average_value is None else str(self.average_value),
        }


class History:
    """Past orders grouped by normalized phone number."""

    def __init__(self) -> None:
        self.customers: dict[str, CustomerHistory] = {}
        self.skipped = 0

    def add(self, phone: str, status: str, amount: Decimal | None = None) -> None:
        local = normalize(phone)
        if local is None:
            self.skipped += 1
            return
        h = self.customers.setdefault(local, CustomerHistory(local))
        kind = normalize_status(status)
        if kind == DELIVERED:
            h.delivered += 1
            if amount:
                h.delivered_value += amount
        elif kind == RETURNED:
            h.returned += 1
        elif kind == CANCELLED:
            h.cancelled += 1
        else:
            h.other += 1

    def get(self, phone: str) -> CustomerHistory | None:
        local = normalize(phone)
        return self.customers.get(local) if local else None

    def __len__(self) -> int:
        return len(self.customers)
