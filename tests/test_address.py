from __future__ import annotations

import pytest

from cod_risk_score import check_address
from cod_risk_score.address import MISSING, NO_AREA, NO_DETAIL, PLACEHOLDER, SHORT


def test_good_english_address() -> None:
    a = check_address("House 12, Road 5, Dhanmondi, Dhaka")
    assert a.ok
    assert a.district == "dhaka" and a.area == "dhanmondi"


def test_good_bangla_address() -> None:
    a = check_address("বাসা ১৪, রোড ২, উত্তরা সেক্টর ৭, ঢাকা")
    assert a.ok
    assert a.district == "ঢাকা" and a.area == "উত্তরা"


def test_old_spellings_and_admin_markers() -> None:
    assert check_address("Village Kalikapur, Sadar, Jhenaidah").ok
    assert check_address("Holding 7, Comilla town").district == "comilla"
    assert check_address("Road 3, Shibpur Thana area").area == "thana"


@pytest.mark.parametrize(
    ("text", "problems"),
    [
        ("", [MISSING]),
        ("test", [PLACEHOLDER]),
        ("N/A", [PLACEHOLDER]),
        ("Dhaka", [PLACEHOLDER]),
        ("aaaa", [PLACEHOLDER]),
        ("Mirpur", [SHORT, NO_DETAIL]),
        ("near the big mosque", [NO_AREA]),
        ("Agrabad C/A, Chattogram", [NO_DETAIL]),
    ],
)
def test_problems(text: str, problems: list[str]) -> None:
    assert check_address(text).problems == problems


def test_word_boundaries() -> None:
    # "feni" must not match inside "Fenicia", "bhola" not inside "abholan"
    a = check_address("House 4, Fenicia Lane, abholan")
    assert a.district is None


def test_extra_areas() -> None:
    assert check_address("House 9, Shibbari more", extra_areas=("Shibbari",)).area == "shibbari"
