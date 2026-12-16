"""Order-dependent tests: both tests share one store, so the result depends on the order."""
from bookstore.orders import Bookstore

store = Bookstore({"BOOK": 5})


def test_buy_all_stock():
    store.place("A", "BOOK", 5, 1000)
    assert store.stock["BOOK"] == 0


def test_buy_one_book():
    store.place("B", "BOOK", 1, 1000)
    assert store.orders["B"]["status"] == "PLACED"
