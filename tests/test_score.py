from __future__ import annotations

from datetime import datetime
from decimal import Decimal

from conftest import EXAMPLES

from cod_risk_score import Blocklist, History, Order, Scorer, Weights, read_orders

GOOD_ADDRESS = "House 12, Road 5, Dhanmondi, Dhaka"


def codes(result) -> set[str]:  # type: ignore[no-untyped-def]
    return {r.code for r in result.reasons}


def test_trusted_customer_scores_low(scorer: Scorer) -> None:
    r = scorer.score(Order("1", "01712345670", GOOD_ADDRESS, Decimal(1450)))
    assert r.score == 0 and r.level == "low" and r.action == "ship"
    assert codes(r) == {"trusted_customer"}


def test_serial_returner_scores_high(scorer: Scorer) -> None:
    r = scorer.score(Order("2", "01556778899", "Flat 3B, Mirpur 10, Dhaka", Decimal(3800)))
    assert r.level == "high"
    assert {"return_history", "many_returns", "cancelled_before"} <= codes(r)
    assert any("75% return rate" in x.text for x in r.reasons)


def test_new_customer_with_fake_details(scorer: Scorer) -> None:
    r = scorer.score(Order("3", "01811111111", "test", Decimal(5000)))
    assert r.level == "high"
    assert {"address_placeholder", "suspicious_phone", "new_customer"} == codes(r)


def test_invalid_phone(scorer: Scorer) -> None:
    r = scorer.score(Order("4", "0171234", GOOD_ADDRESS))
    assert "invalid_phone" in codes(r)
    assert "new_customer" not in codes(r)


def test_value_vs_average(scorer: Scorer) -> None:
    r = scorer.score(Order("5", "01819004455", GOOD_ADDRESS, Decimal(9500)))
    assert "value_vs_average" in codes(r)
    assert any("4.2x" in x.text for x in r.reasons)


def test_high_value_new_customer() -> None:
    r = Scorer().score(Order("6", "01999123456", GOOD_ADDRESS, Decimal(6000)))
    assert "high_value_new" in codes(r)
    r = Scorer().score(Order("6", "01999123456", GOOD_ADDRESS, Decimal(4000)))
    assert "high_value_new" not in codes(r)


def test_blocklist_forces_high(scorer: Scorer) -> None:
    r = scorer.score(Order("7", "+880 1477-665544", GOOD_ADDRESS))
    assert r.score >= 90 and r.level == "high"
    r = scorer.score(Order("8", "01999123456", "House 1, near the BIG MOSQUE, Savar"))
    assert "blocklist" in codes(r)
    r = scorer.score(Order("9", "01999123456", GOOD_ADDRESS, name="fake   buyer"))
    assert "blocklist" in codes(r)


def test_blocklist_file_format(tmp_path) -> None:  # type: ignore[no-untyped-def]
    f = tmp_path / "b.txt"
    f.write_text("# comment\n+8801711000000\nphone: 01811-000000\nname: X Y  # trailing\n\n")
    bl = Blocklist.load(f)
    assert bl.phones == {"01711000000", "01811000000"}
    assert bl.names == {"x y"}


def test_duplicates_within_window() -> None:
    t = datetime(2026, 12, 7, 10, 0)
    orders = [
        Order("a", "01999123456", GOOD_ADDRESS, created_at=t),
        Order("b", "+8801999123456", GOOD_ADDRESS, created_at=t.replace(hour=11)),
        Order("c", "01999123456", GOOD_ADDRESS, created_at=datetime(2026, 12, 9, 10, 0)),
    ]
    res = Scorer().score_all(orders)
    assert ["duplicate" in codes(r) for r in res] == [True, True, False]


def test_duplicate_window_is_configurable() -> None:
    t = datetime(2026, 12, 7, 10, 0)
    orders = [
        Order("a", "01999123456", created_at=t),
        Order("b", "01999123456", created_at=t.replace(hour=13)),
    ]
    res = Scorer(weights=Weights(duplicate_window_hours=2)).score_all(orders)
    assert not any("duplicate" in codes(r) for r in res)


def test_score_is_clamped_and_reasons_sorted(scorer: Scorer) -> None:
    r = scorer.score(Order("x", "01477665544", "", Decimal(9000)), duplicates=3)
    assert r.score == 100
    pts = [x.points for x in r.reasons]
    assert pts == sorted(pts, reverse=True)


def test_custom_weights_and_levels(history: History) -> None:
    w = Weights(new_customer=0, medium_from=5, high_from=50)
    r = Scorer(history, weights=w).score(Order("1", "01999123456", "Mirpur 2, Dhaka, road 3"))
    assert r.score == 0 and r.level == "low"


def test_example_batch_levels(scorer: Scorer) -> None:
    results = scorer.score_all(read_orders(EXAMPLES / "orders.csv"))
    levels = {r.order.order_id: r.level for r in results}
    assert levels == {
        "W-2001": "low",
        "W-2002": "high",
        "W-2003": "high",
        "W-2004": "high",
        "W-2005": "medium",
        "W-2006": "medium",
        "W-2007": "medium",
        "W-2008": "high",
        "W-2009": "high",
        "W-2010": "low",
    }


def test_to_dict(scorer: Scorer) -> None:
    d = scorer.score(Order("1", "01712345670", GOOD_ADDRESS, Decimal(1450))).to_dict()
    assert d["operator"] == "Grameenphone"
    assert d["history"]["delivered"] == 4  # type: ignore[index]
    assert d["address"]["area"] == "dhanmondi"  # type: ignore[index]
