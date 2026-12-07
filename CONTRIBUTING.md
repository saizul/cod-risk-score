# Contributing to cod-risk-score

Thanks for helping out.

## Development setup

```bash
python -m venv .venv && . .venv/bin/activate
pip install -e ".[dev]"
ruff check . && ruff format --check . && mypy && pytest
```

All four must pass; CI runs the tests on Python 3.10, 3.11 and 3.13. Tests never touch the network.

## Data

The sample files in `examples/` are invented. Never commit real customer names, phone numbers or addresses, not even in an issue; replace them with made-up values that show the same problem.

## Rules and weights

Every rule lives in `src/cod_risk_score/score.py` and adds points with a reason code. Weights are in `Weights` so shops can tune them. A new rule needs a reason code, a default weight, a test, and a line in the README table. Area names (districts, thanas, Dhaka areas) are in `areas.py`; additions in English and Bangla are welcome.

## Pull requests

- One change per PR, with a test.
- Update `CHANGELOG.md` under *Unreleased*.
- Keep the library dependency-free (standard library only).

## Good first issues

- Courier API importers (Pathao, Steadfast, RedX) for past order history
- More thana and union names, including Bangla spellings
- Duplicate detection by address similarity, not only phone
- A small Flask/FastAPI webhook example for WooCommerce and Shopify
- Calibrating weights from a shop's own history (logistic regression in a notebook)
