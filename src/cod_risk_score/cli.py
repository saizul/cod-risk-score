"""Command line interface."""

from __future__ import annotations

import argparse
import json
import sys
from decimal import Decimal
from pathlib import Path

from . import __version__
from .csvio import InputError, parse_amount, read_history, read_orders, write_results
from .history import History
from .phone import check_phone
from .score import HIGH, Blocklist, Order, RiskResult, Scorer, Weights

EPILOG = """examples:
  cod-risk-score score orders.csv --history past_orders.csv -o scored.csv
  cod-risk-score score orders.csv --history past.csv --blocklist blocklist.txt --format text
  cod-risk-score check --phone 01712345670 --address "House 12, Road 5, Dhanmondi" --amount 1450
  cod-risk-score phone +8801911000222

CSV columns are matched by name: phone/mobile, address, amount/total/cod_amount,
order_id/invoice, name, created_at/date, status (history). Exit status 3 with
--fail-on-high when any order scores high.
"""


def _scorer(args: argparse.Namespace) -> Scorer:
    history = History()
    for h in args.history or []:
        read_history(h, history)
    blocklist = Blocklist.load(args.blocklist) if args.blocklist else Blocklist()
    w = Weights()
    if args.high_value is not None:
        w.high_value = Decimal(str(args.high_value))
    if args.window_hours is not None:
        w.duplicate_window_hours = args.window_hours
    return Scorer(history, blocklist, w)


def _text(results: list[RiskResult], show_low: bool = True) -> str:
    lines = []
    for r in results:
        if r.level == "low" and not show_low:
            continue
        who = r.phone.normalized or r.order.phone or "?"
        op = f" {r.phone.operator}" if r.phone.operator else ""
        amt = f"  {r.order.amount} BDT" if r.order.amount is not None else ""
        lines.append(f"{r.order.order_id}  {who}{op}{amt}")
        lines.append(f"  score {r.score:>3}  {r.level.upper():<6}  -> {r.action}")
        for reason in r.reasons:
            lines.append(f"    {reason.points:+4d}  {reason.text}")
        lines.append("")
    counts = {lvl: sum(1 for r in results if r.level == lvl) for lvl in ("low", "medium", "high")}
    lines.append(
        f"{len(results)} orders: {counts['low']} low, {counts['medium']} medium, "
        f"{counts['high']} high risk"
    )
    return "\n".join(lines) + "\n"


def _emit(results: list[RiskResult], fmt: str, out_path: str | None, show_low: bool) -> None:
    out = open(out_path, "w", encoding="utf-8", newline="") if out_path else sys.stdout  # noqa: SIM115
    try:
        if fmt == "csv":
            write_results(results, out)
        elif fmt == "json":
            json.dump([r.to_dict() for r in results], out, indent=2, ensure_ascii=False)
            out.write("\n")
        else:
            out.write(_text(results, show_low))
    finally:
        if out_path:
            out.close()


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="cod-risk-score",
        description="Score cash-on-delivery orders for fake-order and return risk (Bangladesh).",
        epilog=EPILOG,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    def common(sp: argparse.ArgumentParser) -> None:
        sp.add_argument("--history", action="append", help="past orders CSV (repeatable)")
        sp.add_argument("--blocklist", help="text file: phones, 'name: X', 'address: Y'")
        sp.add_argument("--high-value", type=float, help="new-customer value threshold (5000)")
        sp.add_argument("--window-hours", type=float, help="duplicate window in hours (24)")
        sp.add_argument("-f", "--format", choices=["text", "json", "csv"])
        sp.add_argument("-o", "--output", help="write to a file")

    s = sub.add_parser("score", help="score every order in a CSV file")
    s.add_argument("orders", help="orders CSV ('-' for stdin)")
    common(s)
    s.add_argument("--only-risky", action="store_true", help="text output: hide low-risk orders")
    s.add_argument("--fail-on-high", action="store_true", help="exit 3 if any order is high risk")

    c = sub.add_parser("check", help="score a single order")
    c.add_argument("--phone", required=True)
    c.add_argument("--address", default="")
    c.add_argument("--amount")
    c.add_argument("--name", default="")
    common(c)

    ph = sub.add_parser("phone", help="validate Bangladesh mobile numbers")
    ph.add_argument("numbers", nargs="+")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.cmd == "phone":
        bad = 0
        for n in args.numbers:
            info = check_phone(n)
            if info.valid:
                extra = f"  (warning: {info.suspicious})" if info.suspicious else ""
                print(f"{n}: valid  {info.e164}  {info.operator}{extra}")
            else:
                bad += 1
                print(f"{n}: INVALID  {info.problem}")
        return 1 if bad else 0
    try:
        scorer = _scorer(args)
        if args.cmd == "check":
            orders = [
                Order(
                    order_id="order",
                    phone=args.phone,
                    address=args.address,
                    amount=parse_amount(args.amount),
                    name=args.name,
                )
            ]
            results = scorer.score_all(orders)
            _emit(results, args.format or "text", args.output, True)
            return 0
        src = sys.stdin if args.orders == "-" else Path(args.orders)
        results = scorer.score_all(read_orders(src))
    except (OSError, InputError) as exc:
        print(f"cod-risk-score: {exc}", file=sys.stderr)
        return 2
    fmt = args.format or ("csv" if args.output and args.output.endswith(".csv") else "text")
    _emit(results, fmt, args.output, not args.only_risky)
    if args.output:
        high = sum(1 for r in results if r.level == HIGH)
        print(
            f"wrote {len(results)} scored orders to {args.output} ({high} high risk)",
            file=sys.stderr,
        )
    if args.fail_on_high and any(r.level == HIGH for r in results):
        return 3
    return 0
