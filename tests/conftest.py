from __future__ import annotations

from pathlib import Path

import pytest

from cod_risk_score import Blocklist, History, Scorer, read_history

EXAMPLES = Path(__file__).parent.parent / "examples"


@pytest.fixture
def history() -> History:
    return read_history(EXAMPLES / "past_orders.csv")


@pytest.fixture
def scorer(history: History) -> Scorer:
    return Scorer(history, Blocklist.load(EXAMPLES / "blocklist.txt"))
