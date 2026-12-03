"""Pruebas del servicio de caja."""

import pytest

from pos.domain.models import PaymentMethod
from pos.services.cart import Cart
from pos.services.cash_service import CashError


def test_open_requires_no_open_session(container):
    container.cash.open(5000)
    with pytest.raises(CashError):
        container.cash.open(1000)


def test_open_and_current(container):
    session = container.cash.open(5000)
    assert session.opening_cents == 5000
    assert container.cash.current() is not None


def test_entries_and_expected(container):
    container.cash.open(10000)
    container.cash.add_entry(5000, "Venta extra")
    expected = container.cash.expected_cents()
    assert expected == 15000


def test_withdrawal_decreases_expected(container):
    container.cash.open(10000)
    container.cash.add_withdrawal(2000, "Retiro")
    assert container.cash.expected_cents() == 8000


def test_operations_require_open_session(container):
    with pytest.raises(CashError):
        container.cash.add_entry(100)


def test_close_with_correct_count(container):
    container.cash.open(10000)
    container.cash.add_entry(5000)
    closed = container.cash.close(15000)
    assert closed.expected_cents == 15000
    assert closed.difference_cents == 0


def test_close_detects_difference(container):
    container.cash.open(10000)
    closed = container.cash.close(9000)
    assert closed.difference_cents == -1000


def test_cut_x_returns_summary(container):
    container.cash.open(10000)
    # Una venta real registra un movimiento de tipo "Venta"
    p = container.catalog.list_products()[0]
    cart = Cart()
    cart.add(p, 1)
    container.sale.checkout(cart, PaymentMethod.CASH, received_cents=99999)
    info = container.cash.cut_x()
    assert info["expected_cents"] == 10000 + info["sales_total_cents"]
    assert info["sales_total_cents"] > 0
    assert info["movement_count"] >= 1


def test_close_requires_session(container):
    with pytest.raises(CashError):
        container.cash.close(100)
