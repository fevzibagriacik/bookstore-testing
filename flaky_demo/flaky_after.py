"""Repaired tests: the fixture gives every test its own store, so the order does not matter."""
import pytest

from bookstore.orders import Bookstore


@pytest.fixture
def store():
    return Bookstore({"BOOK": 5})


def test_buy_all_stock(store):
    store.place("A", "BOOK", 5, 1000)
    assert store.stock["BOOK"] == 0


def test_buy_one_book(store):
    store.place("B", "BOOK", 1, 1000)
    assert store.orders["B"]["status"] == "PLACED"
