"""Address quality checks."""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from .areas import (
    ADMIN_MARKERS_BN,
    ADMIN_MARKERS_EN,
    AREAS_BN,
    AREAS_EN,
    DETAIL_MARKERS_BN,
    DETAIL_MARKERS_EN,
    DISTRICTS_BN,
    DISTRICTS_EN,
)

PLACEHOLDERS = {
    "test", "testing", "asdf", "abc", "xyz", "n/a", "na", "none", "no", "nil", "null", "-",
    ".", "..", "...", "address", "dhaka", "bangladesh", "bd", "same", "home", "office",
}  # fmt: skip

SHORT, NO_AREA, NO_DETAIL, PLACEHOLDER, MISSING = (
    "short",
    "no_area",
    "no_detail",
    "placeholder",
    "missing",
)

_BN_DIGITS = re.compile(r"[০-৯]")


def _has_word(text: str, word: str) -> bool:
    return re.search(r"(?<![a-z])" + re.escape(word) + r"(?![a-z])", text) is not None


@dataclass(frozen=True)
class AddressInfo:
    text: str
    district: str | None = None
    area: str | None = None
    problems: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        return not self.problems


def check_address(
    address: str, *, min_length: int = 15, extra_areas: tuple[str, ...] = ()
) -> AddressInfo:
    text = re.sub(r"\s+", " ", (address or "").strip())
    if not text:
        return AddressInfo(text, problems=[MISSING])
    low = text.lower()
    if low.strip(" .,-") in PLACEHOLDERS or re.fullmatch(r"(.)\1{2,}", low) or "test order" in low:
        return AddressInfo(text, problems=[PLACEHOLDER])

    district = next((d for d in DISTRICTS_EN if _has_word(low, d)), None) or next(
        (d for d in DISTRICTS_BN if d in text), None
    )
    area = (
        next((a for a in (*AREAS_EN, *(x.lower() for x in extra_areas)) if _has_word(low, a)), None)
        or next((a for a in AREAS_BN if a in text), None)
        or next((m for m in ADMIN_MARKERS_EN if m in low), None)
        or next((m for m in ADMIN_MARKERS_BN if m in text), None)
    )
    problems: list[str] = []
    if len(text) < min_length:
        problems.append(SHORT)
    if district is None and area is None:
        problems.append(NO_AREA)
    has_detail = (
        any(ch.isdigit() for ch in text)
        or _BN_DIGITS.search(text) is not None
        or any(_has_word(low, m) for m in DETAIL_MARKERS_EN)
        or any(m in text for m in DETAIL_MARKERS_BN)
    )
    if not has_detail:
        problems.append(NO_DETAIL)
    return AddressInfo(text, district, area, problems)
