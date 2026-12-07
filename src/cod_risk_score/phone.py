"""Bangladesh mobile number validation."""

from __future__ import annotations

import re
from dataclasses import dataclass

OPERATORS = {
    "013": "Grameenphone",
    "017": "Grameenphone",
    "014": "Banglalink",
    "019": "Banglalink",
    "015": "Teletalk",
    "016": "Airtel",
    "018": "Robi",
}

_BN_DIGITS = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_SEPARATORS = re.compile(r"[\s\-().]")


@dataclass(frozen=True)
class PhoneInfo:
    raw: str
    normalized: str | None
    valid: bool
    operator: str | None
    problem: str | None = None
    suspicious: str | None = None

    @property
    def e164(self) -> str | None:
        return "+88" + self.normalized if self.normalized else None


def normalize(raw: str) -> str | None:
    """Return the 11-digit local form (01XXXXXXXXX) or None. Accepts +880, 880, 00880,
    Bangla digits, spaces and dashes."""
    s = _SEPARATORS.sub("", (raw or "").translate(_BN_DIGITS))
    if s.startswith("+"):
        s = s[1:]
    if s.startswith("00880"):
        s = s[4:]
    elif s.startswith("880"):
        s = s[2:]
    elif s.startswith("1") and len(s) == 10:
        s = "0" + s
    return s if re.fullmatch(r"01\d{9}", s) else None


def _suspicious(local: str) -> str | None:
    sub = local[3:]  # the 8 digits after the operator prefix
    if len(set(sub)) == 1:
        return "all digits after the prefix are the same"
    if sub in "0123456789012345" or sub in "9876543210987654":
        return "sequential digits"
    if len(set(sub)) <= 2:
        return "only two distinct digits"
    return None


def check_phone(raw: str) -> PhoneInfo:
    raw = (raw or "").strip()
    if not raw:
        return PhoneInfo(raw, None, False, None, "missing phone number")
    local = normalize(raw)
    if local is None:
        digits = re.sub(r"\D", "", raw.translate(_BN_DIGITS))
        why = "not a Bangladesh mobile number"
        if digits and len(digits) < 11:
            why = f"too short ({len(digits)} digits)"
        elif len(digits) > 13:
            why = f"too long ({len(digits)} digits)"
        return PhoneInfo(raw, None, False, None, why)
    op = OPERATORS.get(local[:3])
    if op is None:
        return PhoneInfo(raw, local, False, None, f"unknown operator prefix {local[:3]}")
    return PhoneInfo(raw, local, True, op, None, _suspicious(local))
