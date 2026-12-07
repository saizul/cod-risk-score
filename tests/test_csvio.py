from __future__ import annotations

import csv
import io
from datetime import datetime
from decimal import Decimal

import pytest
from conftest import EXAMPLES

from cod_risk_score import InputError, Order, Scorer, read_orders, results_to_csv
from cod_risk_score.csvio import _safe, parse_amount, parse_datetime


def test_read_orders_aliases() -> None:
    orders = read_orders(EXAMPLES / "orders.csv")
    assert len(orders) == 10
    o = orders[0]
    assert (o.order_id, o.phone, o.amount) == ("W-2001", "01712345670", Decimal(1450))
    assert o.address.startswith("House 12")
    assert o.created_at == datetime(2026, 12, 7, 10, 5)
    assert o.name == "Rahim Uddin"


def test_read_orders_semicolon_and_bom() -> None:
    data = "﻿Invoice;Mobile;Address;Total\nA1;01712345670;Mirpur;1,250 Tk\n"
    (o,) = read_orders(io.StringIO(data))
    assert (o.order_id, o.phone, o.amount) == ("A1", "01712345670", Decimal("1250"))


def test_read_orders_needs_phone() -> None:
    with pytest.raises(InputError, match="phone"):
        read_orders(io.StringIO("id,address\n1,x\n"))


@pytest.mark.parametrize(
    ("raw", "value"),
    [("1,250", "1250"), ("৳ ১২০০", "1200"), ("BDT 99.5", "99.5"), ("", None), ("abc", None)],
)
def test_parse_amount(raw: str, value: str | None) -> None:
    assert parse_amount(raw) == (Decimal(value) if value else None)


@pytest.mark.parametrize(
    "raw",
    ["2026-12-07 10:05", "2026-12-07T10:05:00Z", "07/12/2026 10:05", "07-12-2026 10:05"],
)
def test_parse_datetime(raw: str) -> None:
    assert parse_datetime(raw) == datetime(2026, 12, 7, 10, 5)


def test_csv_output_keeps_columns_and_adds_results(scorer: Scorer) -> None:
    results = scorer.score_all(read_orders(EXAMPLES / "orders.csv"))
    rows = list(csv.DictReader(io.StringIO(results_to_csv(results))))
    assert rows[0]["customer_name"] == "Rahim Uddin"
    assert rows[0]["risk_level"] == "low"
    assert rows[1]["risk_score"] == "61"
    assert "75% return rate" in rows[1]["risk_reasons"]
    assert rows[9]["phone_normalized"] == "01911000222"


@pytest.mark.parametrize(
    ("value", "escaped"),
    [
        ('=HYPERLINK("x")', True),
        ("@SUM(A1)", True),
        ("+cmd|' /C calc'!A0", True),
        ("-2+3+cmd|' /C calc'!A0", True),
        ("+8801712345670", False),
        ("-150", False),
        ("House 1", False),
    ],
)
def test_formula_injection(value: str, escaped: bool) -> None:
    assert _safe(value).startswith("'") is escaped


def test_csv_without_extra_columns() -> None:
    res = Scorer().score_all([Order("1", "01712345670", "=cmd", Decimal(5))])
    text = results_to_csv(res)
    assert text.splitlines()[0].startswith("order_id,phone,address,amount,risk_score")
    assert ",'=cmd," in text
