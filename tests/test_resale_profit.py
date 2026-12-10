"""Tests for fee math in resale_profit.py.

Run offline with:  pytest
or:  python -m pytest
"""

from resale_profit import compute_profit, ebay_fees, amazon_fees, platform_fees


def test_ebay_fees():
    # sale $25 + shipping $5 = $30 collected
    # 13.25% of 30 = 3.975 + 0.30 = 4.275 -> 4.28 rounded
    result = ebay_fees(25.0, 5.0)
    assert result == 4.28


def test_amazon_fees():
    # sale $25 -> 15% referral = 3.75 + 0.99 closing = 4.74
    result = amazon_fees(25.0, 5.0)
    assert result == 4.74


def test_compute_profit_ebay_positive():
    # Collected $30 - fees $4.28 - shipping $3.00 - supplies $1.00 - purchase $8.00
    # = $13.72 profit
    result = compute_profit(
        purchase_cost=8.00,
        sale_price=25.00,
        shipping_charged=5.00,
        shipping_cost=3.00,
        supplies_cost=1.00,
        platform="ebay",
    )
    assert result["total_collected"] == 30.00
    assert result["fees"] == 4.28
    assert result["profit"] == 13.72
    assert result["margin_percent"] == 45.73


def test_compute_profit_amazon_positive():
    # Collected $30 - fees $4.74 - shipping $3.00 - supplies $1.00 - purchase $8.00
    # = $13.26 profit
    result = compute_profit(
        purchase_cost=8.00,
        sale_price=25.00,
        shipping_charged=5.00,
        shipping_cost=3.00,
        supplies_cost=1.00,
        platform="amazon",
    )
    assert result["total_collected"] == 30.00
    assert result["fees"] == 4.74
    assert result["profit"] == 13.26
    assert result["margin_percent"] == 44.2


def test_compute_profit_loss():
    # Low sale price with high costs = negative profit
    result = compute_profit(
        purchase_cost=20.00,
        sale_price=10.00,
        shipping_charged=5.00,
        shipping_cost=4.00,
        supplies_cost=1.00,
        platform="ebay",
    )
    assert result["profit"] < 0


def test_platform_fees_unknown_raises():
    try:
        platform_fees("etsy", 10.0, 0.0)
    except ValueError:
        return
    raise AssertionError("expected ValueError for unknown platform")
