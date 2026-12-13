"""Pricing tests derived from the EP, BVA and decision tables.

Requirement IDs: R1 negative/zero subtotal, R2 discount, R3 shipping,
R4 order total (rounding, shipping on original subtotal).
"""
import pytest

from bookstore.pricing import discount_rate, shipping_fee, order_total


# R1 - negative subtotals raise ValueError (EP-S1, BVA-S1)
@pytest.mark.parametrize("subtotal", [-1, -500], ids=["BVA-S1", "EP-S1"])
def test_negative_subtotal_raises_in_discount_rate(subtotal):
    with pytest.raises(ValueError):
        discount_rate(subtotal, False, False)


@pytest.mark.parametrize("subtotal", [-1, -500], ids=["BVA-S1", "EP-S1"])
def test_negative_subtotal_raises_in_shipping_fee(subtotal):
    with pytest.raises(ValueError):
        shipping_fee(subtotal, False, False)


def test_negative_subtotal_raises_in_order_total():
    with pytest.raises(ValueError):
        order_total(-1, True, True, True)

# R2 - discount decision table, complete (DT-D R1..R8)
@pytest.mark.parametrize(
    "subtotal, premium, coupon, expected",
    [
        (12000, True, True, 15),
        (12000, True, False, 15),
        (12000, False, True, 5),
        (12000, False, False, 0),
        (5000, True, True, 10),
        (5000, True, False, 10),
        (5000, False, True, 5),
        (5000, False, False, 0),
    ],
    ids=["DT-D-R1", "DT-D-R2", "DT-D-R3", "DT-D-R4",
         "DT-D-R5", "DT-D-R6", "DT-D-R7", "DT-D-R8"],
)
def test_discount_decision_table(subtotal, premium, coupon, expected):
    assert discount_rate(subtotal, premium, coupon) == expected


# R2 - premium threshold boundary at 10,000 (BVA-S4..S6)
@pytest.mark.parametrize(
    "subtotal, expected",
    [(9999, 10), (10000, 15), (10001, 15)],
    ids=["BVA-S4", "BVA-S5", "BVA-S6"],
)
def test_premium_discount_boundary(subtotal, expected):
    assert discount_rate(subtotal, True, False) == expected

# R3 - shipping decision table, complete (DT-S R1..R8)
@pytest.mark.parametrize(
    "subtotal, premium, express, expected",
    [
        (20000, True, True, 0),
        (20000, True, False, 0),
        (20000, False, True, 0),
        (20000, False, False, 0),
        (5000, True, True, 500),
        (5000, True, False, 500),
        (5000, False, True, 1500),
        (5000, False, False, 1000),
    ],
    ids=["DT-S-R1", "DT-S-R2", "DT-S-R3", "DT-S-R4",
         "DT-S-R5", "DT-S-R6", "DT-S-R7", "DT-S-R8"],
)
def test_shipping_decision_table(subtotal, premium, express, expected):
    assert shipping_fee(subtotal, premium, express) == expected


# R3 - free shipping boundary at 15,000 (BVA-S7..S9)
@pytest.mark.parametrize(
    "subtotal, expected",
    [(14999, 1000), (15000, 0), (15001, 0)],
    ids=["BVA-S7", "BVA-S8", "BVA-S9"],
)
def test_free_shipping_boundary(subtotal, expected):
    assert shipping_fee(subtotal, False, False) == expected

# R1, R4 - order totals at the boundaries (BVA-S2..S9)
@pytest.mark.parametrize(
    "subtotal, premium, expected_total",
    [
        (0, False, 1000),
        (1, False, 1001),
        (9999, True, 9500),
        (10000, True, 9000),
        (10001, True, 9001),
        (14999, False, 15999),
        (15000, False, 15000),
        (15001, False, 15001),
    ],
    ids=["BVA-S2", "BVA-S3", "BVA-S4", "BVA-S5",
         "BVA-S6", "BVA-S7", "BVA-S8", "BVA-S9"],
)
def test_order_total_boundaries(subtotal, premium, expected_total):
    assert order_total(subtotal, premium, False, False) == expected_total

# R4 - discount amount is rounded down to whole cents
def test_discount_amount_is_rounded_down():
    # 5% of 9,999 = 499.95 -> 499; total = 9,999 - 499 + 1,000
    assert order_total(9999, False, True, False) == 10500


# R4 - shipping eligibility uses the original subtotal, not the discounted one
def test_free_shipping_uses_original_subtotal():
    # 15% of 16,000 = 2,400; discounted 13,600 is below 15,000,
    # but shipping stays free because the original subtotal is 16,000
    assert order_total(16000, True, False, False) == 13600


# R2, R4 - premium and coupon discounts do not stack
def test_premium_and_coupon_do_not_stack():
    # premium 15% only: 12,000 - 1,800 + 500
    assert order_total(12000, True, True, False) == 10700

