"""Pruebas de los modelos de dominio."""

from datetime import datetime

import pytest

from pos.domain.models import (
    CashSession,
    Payment,
    PaymentMethod,
    Product,
    Sale,
    SaleItem,
)


def test_product_requires_sku_and_name():
    with pytest.raises(ValueError):
        Product(sku="", name="X")
    with pytest.raises(ValueError):
        Product(sku="A", name="")


def test_product_needs_restock():
    p = Product(sku="A", name="Producto", price_cents=1000, stock=3, min_stock=5)
    assert p.needs_restock is True
    p2 = Product(sku="B", name="Producto", price_cents=1000, stock=10, min_stock=5)
    assert p2.needs_restock is False


def test_product_margin():
    p = Product(sku="A", name="Producto", cost_cents=600, price_cents=1000)
    assert p.margin_cents() == 400


def test_sale_item_totals():
    item = SaleItem(
        product_id=1,
        sku="A",
        name="X",
        quantity=2,
        unit_price_cents=1000,
        discount_cents=200,
    )
    assert item.line_total_cents == 2000
    assert item.line_net_cents == 1800


def test_sale_totals_with_tax():
    sale = Sale(
        ticket_number="T1",
        created_at=datetime.now(),
        items=[
            SaleItem(product_id=1, sku="A", name="X", quantity=1, unit_price_cents=10000),
        ],
        payments=[Payment(method=PaymentMethod.CASH, amount_cents=11600)],
    )
    sale._discount_cents = 0
    assert sale.subtotal_cents == 10000
    assert sale.net_cents == 10000
    assert sale.tax_cents == 1600  # 16%
    assert sale.total_cents == 11600
    assert sale.change_cents == 0


def test_sale_change_calculation():
    sale = Sale(
        ticket_number="T2",
        created_at=datetime.now(),
        items=[SaleItem(product_id=1, sku="A", name="X", quantity=1, unit_price_cents=10000)],
        payments=[Payment(method=PaymentMethod.CASH, amount_cents=15000)],
    )
    sale._discount_cents = 0
    assert sale.change_cents == 3400


def test_cash_session_status():
    s = CashSession(id=1, opened_at=datetime.now(), opening_cents=5000, status="open")
    assert s.is_open is True
