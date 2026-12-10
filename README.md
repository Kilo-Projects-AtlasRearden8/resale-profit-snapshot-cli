# Resale Profit Snapshot CLI

True profit per item for eBay and Amazon resellers. A local-first Python CLI
that stores each item as JSON, computes real profit including platform fees,
shipping, supplies, and purchase cost, and exports to CSV. No API keys, no
accounts, no network calls.

Credit: **Asdale Dynamics, LLC**.

## The problem

Resellers flip used goods from thrift stores, garage sales, and liquidation.
They often price with a phone calculator or mental math, which ignores the
platform fees, shipping labels, and packing supplies that eat the margin. The
result: listing an item at a loss, or pricing it so high it never sells.

Example: buy a video game for $8, list it for $25 with $5 shipping. Mental math
says $17 profit. After eBay's ~13% final value fee, the shipping label, and the
bubble mailer, the true profit is only about $3.20.

## Features

- Add items with purchase cost, sale price, shipping, supplies, and platform
- Compute true profit and margin per item
- Local JSON storage (no accounts, no API keys, no network)
- List, view, delete, and export items to CSV
- Tested fee math for eBay and Amazon

## Usage

Clone or copy this folder, then run:

```bash
# Make it executable (first time only)
chmod +x resale_profit.py

# Add an item sold on eBay
./resale_profit.py add "Used Nintendo Switch" \
  --purchase-cost 8.00 \
  --sale-price 25.00 \
  --platform ebay \
  --shipping-charged 5.00 \
  --shipping-cost 3.00 \
  --supplies-cost 1.00

# Add an item sold on Amazon
./resale_profit.py add "Python Programming Book" \
  --purchase-cost 4.00 \
  --sale-price 14.99 \
  --platform amazon \
  --shipping-charged 0.00 \
  --shipping-cost 2.50 \
  --supplies-cost 0.75

# List all tracked items
./resale_profit.py list

# Show true profit for one item
./resale_profit.py profit item_1

# Export all items to CSV
./resale_profit.py export data/profit_export.csv

# Delete an item
./resale_profit.py delete item_2
```

Run with `python3` if you prefer not to make it executable:

```bash
python3 resale_profit.py add "Item title" --purchase-cost 8.00 --sale-price 25.00 --platform ebay
```

## Tests

Fee math is covered by automated tests that run offline:

```bash
python -m pytest
```

or

```bash
python3 -m pytest tests/test_resale_profit.py
```

## Storage

Items are stored in `data/items.json` by default. Change the location with
`--storage`:

```bash
./resale_profit.py --storage /path/to/custom.json add "Item" ...
```

## Credit

Built and maintained by **Asdale Dynamics, LLC** (Indiana, formed Oct 2026).
Beginner-friendly AI education, books, and practical tools.
https://dylanasdale.github.io

## License

MIT License. Copyright (c) 2026 Asdale Dynamics, LLC.
