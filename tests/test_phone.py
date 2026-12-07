from __future__ import annotations

import pytest

from cod_risk_score import check_phone, normalize


@pytest.mark.parametrize(
    ("raw", "expected"),
    [
        ("01712345670", "01712345670"),
        ("+8801712345670", "01712345670"),
        ("8801712345670", "01712345670"),
        ("008801712345670", "01712345670"),
        ("+880 1712-345670", "01712345670"),
        ("(017) 1234 5670", "01712345670"),
        ("1712345670", "01712345670"),
        ("০১৭১২৩৪৫৬৭০", "01712345670"),
        ("0171234567", None),
        ("021234567", None),
        ("", None),
    ],
)
def test_normalize(raw: str, expected: str | None) -> None:
    assert normalize(raw) == expected


@pytest.mark.parametrize(
    ("number", "operator"),
    [
        ("01312345678", "Grameenphone"),
        ("01712345678", "Grameenphone"),
        ("01412345678", "Banglalink"),
        ("01912345678", "Banglalink"),
        ("01512345678", "Teletalk"),
        ("01612345678", "Airtel"),
        ("01812345678", "Robi"),
    ],
)
def test_operators(number: str, operator: str) -> None:
    info = check_phone(number)
    assert info.valid and info.operator == operator
    assert info.e164 == "+88" + number


def test_unknown_prefix_and_lengths() -> None:
    assert check_phone("01212345678").problem == "unknown operator prefix 012"
    assert check_phone("0171234").problem == "too short (7 digits)"
    assert "too long" in (check_phone("01712345678901234").problem or "")
    assert check_phone("").problem == "missing phone number"


@pytest.mark.parametrize(
    ("number", "why"),
    [
        ("01811111111", "same"),
        ("01712345678", "sequential"),
        ("01798765432", "sequential"),
        ("01712121212", "two distinct"),
    ],
)
def test_suspicious(number: str, why: str) -> None:
    s = check_phone(number).suspicious
    assert s is not None and why in s


def test_normal_number_not_suspicious() -> None:
    assert check_phone("01819004455").suspicious is None
