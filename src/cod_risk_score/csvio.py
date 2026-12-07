"""CSV input and output with forgiving column names."""

from __future__ import annotations

import csv
import io
import re
from collections.abc import Iterable
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import TextIO

from .history import History
from .score import Order, RiskResult

ALIASES = {
    "order_id": ("order_id", "order id", "id", "order", "order_no", "order number", "invoice",
                 "invoice_id", "invoice no", "merchant_order_id", "consignment_id"),
    "phone": ("phone", "mobile", "phone_number", "phone number", "customer_phone",
              "customer phone", "recipient_phone", "recipient phone", "billing_phone",
              "contact", "msisdn", "number"),
    "address": ("address", "shipping_address", "shipping address", "customer_address",
                "recipient_address", "recipient address", "delivery_address", "billing_address_1",
                "full_address"),
    "amount": ("amount", "total", "cod_amount", "cod amount", "cod", "order_total",
               "order total", "price", "collectable_amount", "amount_to_collect", "bill"),
    "name": ("name", "customer_name", "customer name", "recipient_name", "recipient name",
             "billing_name", "full_name"),
    "created_at": ("created_at", "date", "order_date", "order date", "created", "time",
                   "datetime", "placed_at"),
    "status": ("status", "delivery_status", "delivery status", "order_status", "order status",
               "state", "result"),
}  # fmt: skip

_BN = str.maketrans("০১২৩৪৫৬৭৮৯", "0123456789")
_DATE_FORMATS = (
    "%Y-%m-%d %H:%M:%S",
    "%Y-%m-%d %H:%M",
    "%Y-%m-%d",
    "%d/%m/%Y %H:%M",
    "%d/%m/%Y %I:%M %p",
    "%d/%m/%Y",
    "%d-%m-%Y %H:%M",
    "%d-%m-%Y",
    "%d %b %Y %H:%M",
    "%d %b %Y",
)


class InputError(ValueError):
    """The CSV file is missing a required column or cannot be read."""


def parse_amount(value: str | None) -> Decimal | None:
    if value is None:
        return None
    s = value.translate(_BN)
    s = re.sub(r"(?i)(bdt|tk\.?|taka|৳|টাকা)", "", s).replace(",", "").strip()
    if not s:
        return None
    try:
        d = Decimal(s)
    except InvalidOperation:
        return None
    return d if d.is_finite() else None


def parse_datetime(value: str | None) -> datetime | None:
    if not value or not value.strip():
        return None
    s = value.strip().translate(_BN)
    try:
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        return dt.replace(tzinfo=None)
    except ValueError:
        pass
    for fmt in _DATE_FORMATS:
        try:
            return datetime.strptime(s, fmt)
        except ValueError:
            continue
    return None


def _columns(fieldnames: Iterable[str]) -> dict[str, str]:
    norm = {
        " ".join(f.lstrip("\ufeff").strip().lower().replace("_", " ").split()): f
        for f in fieldnames
        if f
    }
    out: dict[str, str] = {}
    for key, names in ALIASES.items():
        for n in names:
            n2 = " ".join(n.replace("_", " ").split())
            if n2 in norm:
                out[key] = norm[n2]
                break
    return out


def _reader(path: str | Path | TextIO) -> tuple[csv.DictReader[str], TextIO]:
    f: TextIO = (
        open(path, encoding="utf-8-sig", newline="")  # noqa: SIM115
        if isinstance(path, (str, Path))
        else path
    )
    if not f.seekable():  # stdin or a pipe
        f = io.StringIO(f.read())
    sample = f.read(4096)
    f.seek(0)
    try:
        dialect: type[csv.Dialect] | csv.Dialect = csv.Sniffer().sniff(sample, delimiters=",;\t")
    except csv.Error:
        dialect = csv.excel
    return csv.DictReader(f, dialect=dialect), f


def read_orders(path: str | Path | TextIO) -> list[Order]:
    reader, f = _reader(path)
    try:
        cols = _columns(reader.fieldnames or [])
        if "phone" not in cols:
            raise InputError(
                f"no phone column found (columns: {', '.join(reader.fieldnames or [])})"
            )
        orders = []
        for i, row in enumerate(reader, start=1):

            def get(key: str, row: dict[str, str] = row) -> str:
                c = cols.get(key)
                return (row.get(c) or "").strip() if c else ""

            orders.append(
                Order(
                    order_id=get("order_id") or str(i),
                    phone=get("phone"),
                    address=get("address"),
                    amount=parse_amount(get("amount")),
                    name=get("name"),
                    created_at=parse_datetime(get("created_at")),
                    extra={k: v for k, v in row.items() if k is not None and v is not None},
                )
            )
        return orders
    finally:
        if isinstance(path, (str, Path)):
            f.close()


def read_history(path: str | Path | TextIO, history: History | None = None) -> History:
    reader, f = _reader(path)
    history = history if history is not None else History()
    try:
        cols = _columns(reader.fieldnames or [])
        missing = [k for k in ("phone", "status") if k not in cols]
        if missing:
            raise InputError(
                f"history CSV needs {' and '.join(missing)} column(s) "
                f"(columns: {', '.join(reader.fieldnames or [])})"
            )
        for row in reader:
            amount_col = cols.get("amount")
            history.add(
                row.get(cols["phone"]) or "",
                row.get(cols["status"]) or "",
                parse_amount(row.get(amount_col)) if amount_col else None,
            )
        return history
    finally:
        if isinstance(path, (str, Path)):
            f.close()


def _safe(value: object) -> str:
    """Protect spreadsheet apps from formula injection: prefix ' to values starting with
    =, @, tab, CR, or +/- unless the value is purely a number or phone (+8801...)."""
    s = "" if value is None else str(value)
    if s[:1] in ("=", "@", "\t", "\r") or (
        s[:1] in "+-" and not re.fullmatch(r"[+-][\d\s().-]*", s)
    ):
        return "'" + s
    return s


RESULT_COLUMNS = ("risk_score", "risk_level", "risk_action", "risk_reasons", "phone_normalized",
                  "operator")  # fmt: skip


def write_results(results: list[RiskResult], out: TextIO) -> None:
    base: list[str] = []
    for r in results:
        for k in r.order.extra:
            if k not in base:
                base.append(k)
    if not base:
        base = ["order_id", "phone", "address", "amount"]
    w = csv.writer(out, lineterminator="\n")
    w.writerow([_safe(c) for c in (*base, *RESULT_COLUMNS)])
    for r in results:
        src = r.order.extra or {
            "order_id": r.order.order_id,
            "phone": r.order.phone,
            "address": r.order.address,
            "amount": "" if r.order.amount is None else str(r.order.amount),
        }
        w.writerow(
            [_safe(src.get(c, "")) for c in base]
            + [
                str(r.score),
                r.level,
                r.action,
                _safe("; ".join(str(x) for x in r.reasons)),
                r.phone.normalized or "",
                r.phone.operator or "",
            ]
        )


def results_to_csv(results: list[RiskResult]) -> str:
    buf = io.StringIO()
    write_results(results, buf)
    return buf.getvalue()
