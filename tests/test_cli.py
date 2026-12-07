from __future__ import annotations

import csv
import json
from pathlib import Path

import pytest
from conftest import EXAMPLES

from cod_risk_score.cli import main

ORDERS = str(EXAMPLES / "orders.csv")
HIST = str(EXAMPLES / "past_orders.csv")
BLOCK = str(EXAMPLES / "blocklist.txt")


def test_score_text(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["score", ORDERS, "--history", HIST, "--blocklist", BLOCK]) == 0
    out = capsys.readouterr().out
    assert "W-2009" in out and "on the blocklist" in out
    assert out.strip().endswith("10 orders: 2 low, 3 medium, 5 high risk")


def test_score_only_risky_and_fail_on_high(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["score", ORDERS, "--history", HIST, "--only-risky", "--fail-on-high"]) == 3
    out = capsys.readouterr().out
    assert "W-2001" not in out and "W-2002" in out


def test_score_csv_file(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    out = tmp_path / "scored.csv"
    assert main(["score", ORDERS, "--history", HIST, "-o", str(out)]) == 0
    rows = list(csv.DictReader(out.open(encoding="utf-8")))
    assert len(rows) == 10 and "risk_score" in rows[0]
    assert "wrote 10 scored orders" in capsys.readouterr().err


def test_score_json(capsys: pytest.CaptureFixture[str]) -> None:
    main(["score", ORDERS, "--history", HIST, "-f", "json"])
    data = json.loads(capsys.readouterr().out)
    assert data[0]["order_id"] == "W-2001" and data[0]["level"] == "low"


def test_check_single_order(capsys: pytest.CaptureFixture[str]) -> None:
    args = ["check", "--phone", "01556778899", "--address", "Mirpur 10, Dhaka", "--amount", "3800"]
    assert main([*args, "--history", HIST]) == 0
    out = capsys.readouterr().out
    assert "HIGH" in out and "return rate" in out


def test_phone_command(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["phone", "+8801911000222", "01811111111"]) == 0
    out = capsys.readouterr().out
    assert "+8801911000222  Banglalink" in out and "warning" in out
    assert main(["phone", "12345"]) == 1


def test_missing_file(capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["score", "nope.csv"]) == 2
    assert "cod-risk-score:" in capsys.readouterr().err


def test_score_from_stdin(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    import io
    import sys

    class Pipe(io.StringIO):
        def seekable(self) -> bool:
            return False

    monkeypatch.setattr(sys, "stdin", Pipe("phone,address\n01712345670,House 1 Mirpur Dhaka\n"))
    assert main(["score", "-", "-f", "csv"]) == 0
    assert "risk_score" in capsys.readouterr().out
