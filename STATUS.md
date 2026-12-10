# STATUS

## What was built

`resale-profit-snapshot-cli` — a local-first Python CLI for eBay and Amazon
resellers that calculates the true profit per item. Each item is stored as JSON,
profit is computed from platform fees, shipping, supplies, and purchase cost,
and items can be listed, viewed, deleted, and exported to CSV. No API keys, no
accounts, no network calls.

Files:
- `resale_profit.py` — CLI implementation (fee math, JSON storage, CSV export)
- `tests/test_resale_profit.py` — automated tests for fee math (6 tests)
- `README.md` — usage instructions and project credit
- `LICENSE` — MIT License, Copyright (c) 2026 Asdale Dynamics, LLC
- `idea.md` — product idea and verdict
- `.gitignore` — excludes runtime data and caches
- `STATUS.md` — this file

Credit: Asdale Dynamics, LLC (Indiana, formed Oct 2026).

## How to run it

```bash
# Make executable (first time only)
chmod +x resale_profit.py

# Add an item sold on eBay
./resale_profit.py add "Used Nintendo Switch" \
  --purchase-cost 8.00 \
  --sale-price 25.00 \
  --platform ebay \
  --shipping-charged 5.00 \
  --shipping-cost 3.00 \
  --supplies-cost 1.00

# List all tracked items
./resale_profit.py list

# Show true profit for one item
./resale_profit.py profit item_1

# Export all items to CSV
./resale_profit.py export data/profit_export.csv

# Delete an item
./resale_profit.py delete item_2
```

Or run with `python3` instead of `./`.

## Verification results

Tests (offline, `python3 -m pytest`):

```
collected 6 items
tests/test_resale_profit.py::test_ebay_fees PASSED
tests/test_resale_profit.py::test_amazon_fees PASSED
tests/test_resale_profit.py::test_compute_profit_ebay_positive PASSED
tests/test_resale_profit.py::test_compute_profit_amazon_positive PASSED
tests/test_resale_profit.py::test_compute_profit_loss PASSED
tests/test_resale_profit.py::test_platform_fees_unknown_raises PASSED

6 passed in 0.01s
```

CLI smoke test passed end-to-end:
- `add` created item_1, reported collected $30.00, fees $4.28, profit $13.72, margin 45.73%
- `list` displayed the item
- `profit item_1` showed the full fee/profit breakdown
- `export data/profit_export.csv` wrote a CSV with one row plus header

## Known gaps

- Fee rates are hardcoded representative values (eBay 13.25% final value + $0.30/order; Amazon 15% referral + $0.99 closing). They should be updated as actual fee schedules change; they are easy to edit at the top of `resale_profit.py`.
- No input validation beyond platform choice and float parsing (e.g. negative costs are accepted).
- Storage is a single JSON file; no locking, so concurrent writes could corrupt it (single-user local tool by design).
- No packaging (`setup.py`/`pyproject.toml`); run directly as a script.
- Storage path defaults to `data/items.json` relative to the current working directory.
