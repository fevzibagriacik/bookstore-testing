"""Order and inventory tests derived from the EP, BVA and state-transition tables.

Requirement IDs: R5 order validation, R6 successful order,
R7 valid transitions, R8 invalid transitions and unknown IDs.
"""
import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def shop():
    """A fresh store for every test: SKU 'A' with 5 items in stock."""
    return Bookstore({'A': 5})


@pytest.fixture
def placed_shop(shop):
    """Store with order 'O1' (2 x 2,000) placed; stock of 'A' becomes 3."""
    shop.place('O1', 'A', 2, 2000)
    return shop


# R5 - invalid orders raise ValueError and change nothing
@pytest.mark.parametrize(
    "order_id, sku, quantity, unit_price",
    [
        ('O1', 'A', -2, 2000),
        ('O1', 'A', 0, 2000),
        ('O1', 'A', 6, 2000),
        ('O1', 'A', 1, -500),
        ('O1', 'A', 1, 0),
        ('O1', 'Z', 1, 2000),
    ],
    ids=["EP-Q1", "BVA-Q1", "EP-K3/BVA-K3", "EP-U2", "BVA-U1", "EP-SKU2"],
)
def test_invalid_order_raises_and_changes_nothing(shop, order_id, sku,
                                                  quantity, unit_price):
    with pytest.raises(ValueError):
        shop.place(order_id, sku, quantity, unit_price)
    assert shop.stock == {'A': 5}
    assert shop.orders == {}

# R5 - EP-K4: initial stock 0 makes every order invalid
def test_order_with_zero_stock_raises():
    shop = Bookstore({'A': 0})
    with pytest.raises(ValueError):
        shop.place('O1', 'A', 1, 2000)
    assert shop.stock == {'A': 0}
    assert shop.orders == {}


# R5 - EP-I2: a duplicate order ID is rejected and the first order is kept
def test_duplicate_order_id_raises_and_keeps_first_order(placed_shop):
    first_order = dict(placed_shop.orders['O1'])
    with pytest.raises(ValueError):
        placed_shop.place('O1', 'A', 1, 2000)
    assert placed_shop.stock == {'A': 3}
    assert placed_shop.orders == {'O1': first_order}


# R5, R6 - valid quantities, including exactly the available stock
@pytest.mark.parametrize(
    "quantity, expected_stock",
    [(1, 4), (2, 3), (4, 1), (5, 0)],
    ids=["BVA-Q2", "BVA-Q3/EP-K1", "BVA-K1", "BVA-K2/EP-K2"],
)
def test_valid_quantity_is_accepted(shop, quantity, expected_stock):
    shop.place('O1', 'A', quantity, 2000)
    assert shop.stock['A'] == expected_stock
    assert shop.orders['O1']['status'] == 'PLACED'


# R5 - BVA-U2: the smallest positive unit price is accepted
def test_unit_price_one_is_accepted(shop):
    shop.place('O1', 'A', 1, 1)
    assert shop.stock['A'] == 4
    assert shop.orders['O1']['status'] == 'PLACED'

# R6 - ST-1: a successful order reduces stock, stores its total and is PLACED
def test_successful_order_stores_total_and_status(shop):
    total = shop.place('O1', 'A', 2, 2000)
    # subtotal 4,000, no discount, standard shipping 1,000
    assert total == 5000
    assert shop.stock['A'] == 3
    assert shop.orders['O1'] == {'sku': 'A', 'quantity': 2,
                                 'total': 5000, 'status': 'PLACED'}


# R7 - ST-2: shipping a PLACED order
def test_ship_placed_order(placed_shop):
    placed_shop.ship('O1')
    assert placed_shop.orders['O1']['status'] == 'SHIPPED'
    assert placed_shop.stock['A'] == 3


# R7 - ST-3: cancelling a PLACED order restores the stock
def test_cancel_placed_order_restores_stock(placed_shop):
    placed_shop.cancel('O1')
    assert placed_shop.orders['O1']['status'] == 'CANCELLED'
    assert placed_shop.stock['A'] == 5

# R8 - ST-4, ST-5: SHIPPED is terminal
@pytest.mark.parametrize("event", ["ship", "cancel"], ids=["ST-4", "ST-5"])
def test_shipped_order_is_terminal(placed_shop, event):
    placed_shop.ship('O1')
    with pytest.raises(ValueError):
        getattr(placed_shop, event)('O1')
    assert placed_shop.orders['O1']['status'] == 'SHIPPED'
    assert placed_shop.stock['A'] == 3


# R8 - ST-6, ST-7: CANCELLED is terminal and stock is restored only once
@pytest.mark.parametrize("event", ["ship", "cancel"], ids=["ST-6", "ST-7"])
def test_cancelled_order_is_terminal(placed_shop, event):
    placed_shop.cancel('O1')
    with pytest.raises(ValueError):
        getattr(placed_shop, event)('O1')
    assert placed_shop.orders['O1']['status'] == 'CANCELLED'
    assert placed_shop.stock['A'] == 5


# R8 - ST-8, ST-9: unknown order IDs raise KeyError
@pytest.mark.parametrize("event", ["ship", "cancel"], ids=["ST-8", "ST-9"])
def test_unknown_order_id_raises_key_error(shop, event):
    with pytest.raises(KeyError):
        getattr(shop, event)('X9')
    assert shop.stock == {'A': 5}
    assert shop.orders == {}