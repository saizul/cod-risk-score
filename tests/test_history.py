from __future__ import annotations

import io
from decimal import Decimal

import pytest

from cod_risk_score import History, InputError, normalize_status, read_history


@pytest.mark.parametrize(
    ("raw", "kind"),
    [
        ("Delivered", "delivered"),
        ("partial_delivered", "delivered"),
        ("RTO", "returned"),
        ("Return to origin", "returned"),
        ("customer refused", "returned"),
        ("Cancelled", "cancelled"),
        ("canceled", "cancelled"),
        ("in_transit", "other"),
    ],
)
def test_normalize_status(raw: str, kind: str) -> None:
    assert normalize_status(raw) == kind


def test_history_groups_phone_formats(history: History) -> None:
    n = history.get("01819004455")
    assert n is not None
    assert (n.delivered, n.returned) == (2, 1)  # +880..., plain and dashed forms merged
    assert n.average_value == Decimal("2250.00")
    assert n.return_rate == pytest.approx(1 / 3)


def test_history_counts(history: History) -> None:
    k = history.get("+8801556778899")
    assert k is not None
    assert (k.delivered, k.returned, k.cancelled, k.total) == (1, 3, 1, 5)
    assert history.get("01700000000") is None
    assert len(history) == 6


def test_history_requires_status_column() -> None:
    with pytest.raises(InputError, match="status"):
        read_history(io.StringIO("phone,amount\n01712345670,100\n"))


def test_history_skips_invalid_phones() -> None:
    h = read_history(io.StringIO("mobile;delivery_status\n123;delivered\n01712345670;returned\n"))
    assert h.skipped == 1 and len(h) == 1
