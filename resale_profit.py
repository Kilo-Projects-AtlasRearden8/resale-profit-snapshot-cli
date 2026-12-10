#!/usr/bin/env python3
"""resale-profit-snapshot-cli

True profit per item for eBay and Amazon resellers.

Local-first Python CLI. Stores each item as JSON, computes real profit
including platform fees, shipping, supplies, and purchase cost, and
exports to CSV. No API keys, no accounts, no network calls.

Credit: Asdale Dynamics, LLC.
"""

import argparse
import csv
import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Fee rate constants (documented, easy to adjust as fee schedules change)
# ---------------------------------------------------------------------------
# eBay final value fee on the total the buyer pays (item price + shipping),
# plus a per-order payment processing fee. Rates vary by category; these are
# representative typical values for most non-media categories.
EBAY_FINAL_VALUE_FEE_RATE = 0.1325
EBAY_PER_ORDER_FEE = 0.30

# Amazon referral fee on the sale price for most categories, plus the
# per-item closing fee for Individual selling plan sellers ($0.99/item).
AMAZON_REFERRAL_FEE_RATE = 0.15
AMAZON_CLOSING_FEE = 0.99


def ebay_fees(sale_price: float, shipping_charged: float) -> float:
    """Total eBay fees the seller pays on one sale."""
    total_collected = sale_price + shipping_charged
    return round(total_collected * EBAY_FINAL_VALUE_FEE_RATE + EBAY_PER_ORDER_FEE, 2)


def amazon_fees(sale_price: float, shipping_charged: float) -> float:
    """Total Amazon fees the seller pays on one sale."""
    return round(sale_price * AMAZON_REFERRAL_FEE_RATE + AMAZON_CLOSING_FEE, 2)


def platform_fees(platform: str, sale_price: float, shipping_charged: float) -> float:
    """Return platform fees for the given platform."""
    if platform == "ebay":
        return ebay_fees(sale_price, shipping_charged)
    if platform == "amazon":
        return amazon_fees(sale_price, shipping_charged)
    raise ValueError(f"unknown platform: {platform}")


def compute_profit(
    purchase_cost: float,
    sale_price: float,
    shipping_charged: float,
    shipping_cost: float,
    supplies_cost: float,
    platform: str,
) -> dict:
    """Compute true profit and margin for one resale item.

    Money the seller keeps:
        total_collected = sale_price + shipping_charged   (buyer pays both)

    Money out:
        platform_fees       (eBay/Amazon take their cut)
        shipping_cost       (shipping label / postage)
        supplies_cost       (bubble mailer, tape, labels)
        purchase_cost       (what the seller paid for the item)

    Profit = total_collected - all money out.
    Margin = profit / total_collected.
    """
    total_collected = sale_price + shipping_charged
    fees = platform_fees(platform, sale_price, shipping_charged)
    profit = (
        total_collected
        - fees
        - shipping_cost
        - supplies_cost
        - purchase_cost
    )
    margin = (profit / total_collected * 100.0) if total_collected > 0 else 0.0
    return {
        "total_collected": round(total_collected, 2),
        "fees": round(fees, 2),
        "shipping_cost": round(shipping_cost, 2),
        "supplies_cost": round(supplies_cost, 2),
        "purchase_cost": round(purchase_cost, 2),
        "profit": round(profit, 2),
        "margin_percent": round(margin, 2),
    }


def new_item_id(storage_path: Path) -> str:
    """Generate the next item id."""
    data = load_storage(storage_path)
    existing = {item["id"] for item in data.get("items", [])}
    n = 1
    while f"item_{n}" in existing:
        n += 1
    return f"item_{n}"


def ensure_storage(storage_path: Path) -> None:
    """Make sure the storage file exists with a valid shape."""
    if not storage_path.exists():
        storage_path.parent.mkdir(parents=True, exist_ok=True)
        write_storage(storage_path, {"items": []})


def load_storage(storage_path: Path) -> dict:
    """Load items from the JSON storage file."""
    ensure_storage(storage_path)
    with open(storage_path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def write_storage(storage_path: Path, data: dict) -> None:
    """Persist items to the JSON storage file."""
    storage_path.parent.mkdir(parents=True, exist_ok=True)
    with open(storage_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2)


def add_item(
    storage_path: Path,
    title: str,
    purchase_cost: float,
    sale_price: float,
    platform: str,
    shipping_charged: float,
    shipping_cost: float,
    supplies_cost: float,
) -> dict:
    """Add one item and return its record including computed profit."""
    item = {
        "id": new_item_id(storage_path),
        "title": title,
        "platform": platform,
        "purchase_cost": float(purchase_cost),
        "sale_price": float(sale_price),
        "shipping_charged": float(shipping_charged),
        "shipping_cost": float(shipping_cost),
        "supplies_cost": float(supplies_cost),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    data = load_storage(storage_path)
    data.setdefault("items", []).append(item)
    write_storage(storage_path, data)
    return item


def list_items(storage_path: Path) -> list:
    """Return all stored items."""
    return load_storage(storage_path).get("items", [])


def item_profit(item: dict) -> dict:
    """Compute profit snapshot for a stored item record."""
    return compute_profit(
        purchase_cost=item["purchase_cost"],
        sale_price=item["sale_price"],
        shipping_charged=item["shipping_charged"],
        shipping_cost=item["shipping_cost"],
        supplies_cost=item["supplies_cost"],
        platform=item["platform"],
    )


def delete_item(storage_path: Path, item_id: str) -> bool:
    """Remove an item by id. Returns True if deleted."""
    data = load_storage(storage_path)
    items = data.get("items", [])
    filtered = [item for item in items if item.get("id") != item_id]
    if len(filtered) == len(items):
        return False
    data["items"] = filtered
    write_storage(storage_path, data)
    return True


def export_csv(storage_path: Path, csv_path: Path) -> int:
    """Export all items with profit snapshots to CSV. Returns row count."""
    items = list_items(storage_path)
    fieldnames = [
        "id",
        "title",
        "platform",
        "purchase_cost",
        "sale_price",
        "shipping_charged",
        "shipping_cost",
        "supplies_cost",
        "total_collected",
        "fees",
        "profit",
        "margin_percent",
        "created_at",
    ]
    csv_path.parent.mkdir(parents=True, exist_ok=True)
    with open(csv_path, "w", encoding="utf-8", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=fieldnames)
        writer.writeheader()
        count = 0
        for item in items:
            snapshot = item_profit(item)
            row = {
                "id": item["id"],
                "title": item["title"],
                "platform": item["platform"],
                "purchase_cost": item["purchase_cost"],
                "sale_price": item["sale_price"],
                "shipping_charged": item["shipping_charged"],
                "shipping_cost": item["shipping_cost"],
                "supplies_cost": item["supplies_cost"],
                "total_collected": snapshot["total_collected"],
                "fees": snapshot["fees"],
                "profit": snapshot["profit"],
                "margin_percent": snapshot["margin_percent"],
                "created_at": item["created_at"],
            }
            writer.writerow(row)
            count += 1
    return count


def fmt_money(value: float) -> str:
    return f"${value:,.2f}"


def cmd_add(args: argparse.Namespace) -> int:
    storage_path = Path(args.storage)
    if args.platform not in ("ebay", "amazon"):
        print(f"error: platform must be 'ebay' or 'amazon', got {args.platform}")
        return 1
    item = add_item(
        storage_path,
        title=args.title,
        purchase_cost=args.purchase_cost,
        sale_price=args.sale_price,
        platform=args.platform,
        shipping_charged=args.shipping_charged,
        shipping_cost=args.shipping_cost,
        supplies_cost=args.supplies_cost,
    )
    snapshot = item_profit(item)
    print(f"Added {item['id']}: {item['title']}")
    print(f"  Platform:   {item['platform']}")
    print(f"  Collected:  {fmt_money(snapshot['total_collected'])}")
    print(f"  Fees:       {fmt_money(snapshot['fees'])}")
    print(f"  Profit:     {fmt_money(snapshot['profit'])}")
    print(f"  Margin:     {snapshot['margin_percent']}%")
    return 0


def cmd_list(args: argparse.Namespace) -> int:
    items = list_items(Path(args.storage))
    if not items:
        print("No items stored yet.")
        return 0
    for item in items:
        snapshot = item_profit(item)
        print(
            f"{item['id']} | {item['title']} | {item['platform']} | "
            f"sale {fmt_money(item['sale_price'])} | "
            f"profit {fmt_money(snapshot['profit'])} | "
            f"margin {snapshot['margin_percent']}%"
        )
    return 0


def cmd_profit(args: argparse.Namespace) -> int:
    items = list_items(Path(args.storage))
    item = next((i for i in items if i.get("id") == args.id), None)
    if item is None:
        print(f"error: item {args.id} not found")
        return 1
    snapshot = item_profit(item)
    print(f"Item: {item['id']} - {item['title']}")
    print(f"Platform:  {item['platform']}")
    print(f"Purchased: {fmt_money(item['purchase_cost'])}")
    print(f"Listed at: {fmt_money(item['sale_price'])}")
    print(f"Shipping charged to buyer: {fmt_money(item['shipping_charged'])}")
    print(f"Total collected:  {fmt_money(snapshot['total_collected'])}")
    print(f"Platform fees:    {fmt_money(snapshot['fees'])}")
    print(f"Shipping cost:    {fmt_money(snapshot['shipping_cost'])}")
    print(f"Supplies cost:    {fmt_money(snapshot['supplies_cost'])}")
    print(f"Purchase cost:    {fmt_money(snapshot['purchase_cost'])}")
    print(f"{'=' * 30}")
    print(f"TRUE PROFIT:      {fmt_money(snapshot['profit'])}")
    print(f"MARGIN:           {snapshot['margin_percent']}%")
    return 0


def cmd_delete(args: argparse.Namespace) -> int:
    if delete_item(Path(args.storage), args.id):
        print(f"Deleted {args.id}")
        return 0
    print(f"error: item {args.id} not found")
    return 1


def cmd_export(args: argparse.Namespace) -> int:
    count = export_csv(Path(args.storage), Path(args.output))
    print(f"Exported {count} item(s) to {args.output}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="resale-profit",
        description="True profit per item for eBay and Amazon resellers.",
    )
    parser.add_argument(
        "--storage",
        default="data/items.json",
        help="Path to JSON storage file (default: data/items.json)",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_add = sub.add_parser("add", help="Add an item to track")
    p_add.add_argument("title", help="Item title")
    p_add.add_argument("--purchase-cost", type=float, required=True)
    p_add.add_argument("--sale-price", type=float, required=True)
    p_add.add_argument("--platform", choices=["ebay", "amazon"], required=True)
    p_add.add_argument("--shipping-charged", type=float, default=0.0,
                       help="Shipping amount charged to the buyer")
    p_add.add_argument("--shipping-cost", type=float, default=0.0,
                       help="Actual shipping label/postage cost")
    p_add.add_argument("--supplies-cost", type=float, default=0.0,
                       help="Packaging supplies cost")
    p_add.set_defaults(func=cmd_add)

    p_list = sub.add_parser("list", help="List tracked items")
    p_list.set_defaults(func=cmd_list)

    p_profit = sub.add_parser("profit", help="Show true profit for an item")
    p_profit.add_argument("id", help="Item id (e.g. item_1)")
    p_profit.set_defaults(func=cmd_profit)

    p_delete = sub.add_parser("delete", help="Delete a tracked item")
    p_delete.add_argument("id", help="Item id")
    p_delete.set_defaults(func=cmd_delete)

    p_export = sub.add_parser("export", help="Export items to CSV")
    p_export.add_argument("output", help="Output CSV path")
    p_export.set_defaults(func=cmd_export)

    return parser


def main(argv=None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    sys.exit(main())
