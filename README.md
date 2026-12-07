# cod-risk-score

[![CI](https://github.com/saizul/cod-risk-score/actions/workflows/ci.yml/badge.svg)](https://github.com/saizul/cod-risk-score/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/saizul/cod-risk-score?sort=semver)](https://github.com/saizul/cod-risk-score/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

**Decide which cash-on-delivery orders to ship, which to call first and which to ask for an advance, using your own delivery history. Every score from 0 to 100 comes with the reasons behind it.**

## Why

In Bangladesh most online orders, and almost all Facebook-commerce orders, are cash on delivery. A returned parcel costs the shop the delivery charge both ways, packaging and blocked stock, and a few customers order from several shops and refuse most parcels. Courier "fraud check" tools only see that courier's data and give a number without telling you why.

`cod-risk-score` runs on your machine with your own past orders, needs no account and no network, and explains every point it adds:

- **Phone**: validates Bangladesh mobile numbers in any format (`+880`, `880`, `01...`, spaces, dashes, Bangla digits), names the operator (Grameenphone, Robi, Airtel, Banglalink, Teletalk), and flags numbers like `01811111111` or `01712345678`.
- **History**: delivered vs returned vs cancelled from a CSV of past orders (your shop's export or a courier report), matched by phone in any format. Return rate, number of returns, earlier cancellations, and a bonus for trusted repeat customers.
- **Address**: too short, placeholder text (`test`, `n/a`, `Dhaka`), no recognisable area, thana or district (all 64 districts plus busy Dhaka and Chattogram areas, in English and Bangla), no house/road/village detail.
- **Order value**: far above this customer's average delivered order, or a high-value first order.
- **Duplicates**: several orders from the same phone within a time window (24 hours by default).
- **Blocklist**: phones, names and address keywords.
- **CSV in, CSV out**: keeps all your columns and adds `risk_score`, `risk_level`, `risk_action` and `risk_reasons`. Output is safe to open in Excel or Google Sheets (formula injection is neutralised).

## Install

```bash
pip install git+https://github.com/saizul/cod-risk-score
```

Python 3.10+, no runtime dependencies.

## Usage

```bash
# score today's orders using your past orders
cod-risk-score score orders.csv --history past_orders.csv --blocklist blocklist.txt

# write a spreadsheet with the score columns added
cod-risk-score score orders.csv --history past_orders.csv -o scored.csv

# only the orders that need attention; exit 3 if any is high risk (for scripts)
cod-risk-score score orders.csv --history past_orders.csv --only-risky --fail-on-high

# one order, e.g. from a chat
cod-risk-score check --phone 01556778899 --address "Flat 3B, Mirpur 10, Dhaka" --amount 3800 \
    --history past_orders.csv

# just the phone numbers
cod-risk-score phone +8801911000222 01811111111 0171234
```

Try it with the bundled sample data in [`examples/`](examples/):

```text
$ cod-risk-score score examples/orders.csv --history examples/past_orders.csv \
    --blocklist examples/blocklist.txt --only-risky
W-2002  01556778899 Teletalk  3800 BDT
  score  61  HIGH    -> ask for advance payment (delivery charge or full) or hold
     +41  returned 3 of 4 shipped orders (75% return rate)
     +15  3 returns in history
      +5  1 earlier order(s) cancelled

W-2003  01811111111 Robi  5000 BDT
  score  65  HIGH    -> ask for advance payment (delivery charge or full) or hold
     +35  address looks fake: 'test'
     +20  phone looks made up (all digits after the prefix are the same)
     +10  no earlier orders from this phone

W-2004  0171234  1200 BDT
  score  65  HIGH    -> ask for advance payment (delivery charge or full) or hold
     +45  invalid phone: too short (7 digits)
     +15  address is very short (6 characters)
      +5  address has no house, road or village detail

W-2005  01999123456 Banglalink  900 BDT
  score  30  MEDIUM  -> call to confirm before shipping
     +20  1 other order(s) from this phone within 24 hours
     +10  no earlier orders from this phone

W-2007  01819004455 Robi  9500 BDT
  score  33  MEDIUM  -> call to confirm before shipping
     +18  returned 1 of 3 shipped orders (33% return rate)
     +15  order value 9500 is 4.2x this customer's average 2250.00

W-2008  01633221100 Airtel  1750 BDT
  score  60  HIGH    -> ask for advance payment (delivery charge or full) or hold
     +55  returned 2 of 2 shipped orders (100% return rate)
      +5  address has no house, road or village detail

W-2009  01477665544 Banglalink  8500 BDT
  score 100  HIGH    -> ask for advance payment (delivery charge or full) or hold
     +90  phone 01477665544 is on the blocklist
     +15  address has no recognisable area, thana or district
     +15  order value 8500 above 5000 with no delivered history
     +10  no earlier orders from this phone

10 orders: 2 low, 3 medium, 5 high risk
```

(`W-2006`, the second half of the duplicate pair, is trimmed.) A trusted customer with four delivered orders scores 0 (`trusted customer: 4 delivered, 0 returned (-20)`).

```text
$ cod-risk-score phone +8801911000222 01811111111 0171234
+8801911000222: valid  +8801911000222  Banglalink
01811111111: valid  +8801811111111  Robi  (warning: all digits after the prefix are the same)
0171234: INVALID  too short (7 digits)
```

## Input files

**Orders** (`orders.csv`): any CSV with a phone column. Columns are matched by name, so exports from WooCommerce, Shopify, Facebook order sheets and courier panels usually work as they are. Comma, semicolon and tab separators are detected.

| Field | Accepted column names (case and `_`/space insensitive) |
| --- | --- |
| phone (required) | phone, mobile, customer_phone, recipient_phone, billing_phone, contact, msisdn |
| address | address, shipping_address, customer_address, recipient_address, delivery_address |
| amount | amount, total, cod_amount, order_total, collectable_amount, price |
| order id | order_id, id, invoice, order_no, merchant_order_id, consignment_id |
| name | name, customer_name, recipient_name, billing_name |
| time | created_at, date, order_date, placed_at (ISO, `dd/mm/yyyy`, `dd-mm-yyyy`) |

Amounts like `1,250`, `৳ ১২০০` and `BDT 99.5` are understood.

**History** (`--history past_orders.csv`, repeatable): phone and status columns, amount optional. Status values such as `delivered`, `partial_delivered`, `returned`, `RTO`, `return to origin`, `refused`, `failed delivery`, `cancelled` are recognised; anything else counts as "other".

**Blocklist** (`--blocklist`): one entry per line.

```text
# a bare number is a phone, in any format
01477665544
name: Fake Buyer
address: big mosque
```

## How the score works

Points are added per rule, the total is clamped to 0..100, and a blocklist match is at least 90.

| Rule | Default points |
| --- | --- |
| Invalid phone (wrong length, unknown prefix) | +45 |
| Phone looks made up (repeated or sequential digits) | +20 |
| On the blocklist | 90 minimum |
| No earlier orders from this phone | +10 |
| Return rate (returned / (delivered + returned)) | up to +55 |
| 3 or more returns | +15 |
| Earlier cancellations | +5 each, max +15 |
| Trusted customer (3+ delivered, under 10% returns) | -20 |
| Some deliveries, no returns | -5 |
| Address missing / placeholder | +35 |
| Address very short (under 15 characters) | +15 |
| No area, thana or district | +15 |
| No house, road or village detail | +5 |
| Order over 3x the customer's average delivered order | +15 |
| First order above 5000 BDT | +15 |
| Other orders from the same phone within 24 hours | +20 |

Levels: **low** under 30 (ship), **medium** 30 to 59 (call to confirm), **high** 60 and above (ask for an advance or hold). All weights and thresholds are fields of `Weights`.

## Python API

```python
from decimal import Decimal
from cod_risk_score import Order, Scorer, Weights, read_history

scorer = Scorer(read_history("past_orders.csv"), weights=Weights(high_value=Decimal(8000)))
r = scorer.score(Order("W-2002", "01556778899", "Flat 3B, Mirpur 10, Dhaka", Decimal(3800)))
print(r.score, r.level, r.action)           # 61 high ask for advance payment ...
for reason in r.reasons:
    print(reason.code, reason.points, reason.text)
```

Use `scorer.score_all(orders)` for batches (it finds duplicates) and `r.to_dict()` for JSON.

## Privacy

Order files contain customers' names, phones and addresses. The tool reads them locally and sends nothing anywhere. Keep the history and blocklist files out of public repositories, and treat a high score as a reason to call or ask for an advance, not as proof that a customer is dishonest.

## Contributing

Issues and pull requests are welcome, especially more area names and courier export formats. See [CONTRIBUTING.md](CONTRIBUTING.md). Security reports: [SECURITY.md](SECURITY.md).

## License

MIT, [Saizul Amin](https://saizul.com/).
