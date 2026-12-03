"""Pruebas del servicio de venta (cobro atómico)."""

import pytest

from pos.domain.models import PaymentMethod
from pos.services.cart import Cart
from pos.services.sale_service import SaleError


def test_checkout_completes_and_decreases_stock(container):
    p = container.catalog.list_products()[0]
    cart = Cart()
    cart.add(p, 2)
    sale = container.sale.checkout(cart, PaymentMethod.CASH, received_cents=50000)
    assert sale.total_cents > 0
    assert sale.status.value == "completed"
    # Stock reducido
    updated = container.catalog.get_product(p.id)
    assert updated.stock == p.stock - 2


def test_checkout_insufficient_stock_is_atomic(container):
    p = container.catalog.list_products()[0]
    cart = Cart()
    cart.add(p, 1)
    # Simular que el stock se reduce entre agregar y cobrar (otra venta/merma)
    container.inventory.apply_movement(p.id, "adjustment_out", -(p.stock))
    with pytest.raises(SaleError):
        container.sale.checkout(cart, PaymentMethod.CASH, received_cents=999999)
    # Nada se guardó
    assert container.db.scalar("SELECT COUNT(*) FROM sales") == 0
    assert container.catalog.get_product(p.id).stock == 0


def test_checkout_empty_cart_raises(container):
    cart = Cart()
    with pytest.raises(SaleError):
        container.sale.checkout(cart, PaymentMethod.CASH, received_cents=1000)


def test_checkout_cash_change(container):
    p = container.catalog.list_products()[0]
    cart = Cart()
    cart.add(p, 1)
    total = cart.total_cents()
    sale = container.sale.checkout(cart, PaymentMethod.CASH, received_cents=total + 2000)
    assert sale.change_cents == 2000


def test_checkout_insufficient_cash_raises(container):
    p = container.catalog.list_products()[0]
    cart = Cart()
    cart.add(p, 1)
    with pytest.raises(SaleError):
        container.sale.checkout(cart, PaymentMethod.CASH, received_cents=1)


def test_checkout_records_audit(container):
    p = container.catalog.list_products()[0]
    cart = Cart()
    cart.add(p, 1)
    container.sale.checkout(cart, PaymentMethod.CASH, received_cents=99999)
    logs = container.db.rows("SELECT action, detail FROM audit_log WHERE action='venta'")
    assert len(logs) == 1


def test_hold_and_resume(container):
    p = container.catalog.list_products()[0]
    cart = Cart()
    cart.add(p, 2)
    hold_id = container.sale.hold(cart)
    resumed = container.sale.resume_hold(hold_id)
    assert resumed.total_items() == 2
    container.sale.release_hold(hold_id)
    assert container.sale.list_holds() == []
