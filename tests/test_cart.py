"""Pruebas del carrito de compra."""

from pos.domain.models import Product
from pos.services.cart import Cart


def _product(sku="A", name="Producto", price=1000, stock=10):
    return Product(sku=sku, name=name, price_cents=price, stock=stock, cost_cents=600)


def test_add_and_increment():
    cart = Cart()
    p = _product()
    cart.add(p, 1)
    cart.add(p, 1)
    assert cart.items[0].quantity == 2
    assert cart.total_items() == 2


def test_add_limited_by_stock():
    cart = Cart()
    p = _product(stock=3)
    cart.add(p, 5)
    assert cart.items[0].quantity == 3


def test_set_quantity_respects_stock():
    cart = Cart()
    p = _product(stock=4)
    cart.add(p, 1)
    cart.set_quantity(p.id, 10)
    assert cart.items[0].quantity == 4


def test_line_discount():
    cart = Cart()
    p = _product(price=1000)
    cart.add(p, 2)
    cart.set_line_discount(p.id, 500)
    assert cart.items[0].line_net_cents == 1500


def test_global_discount():
    cart = Cart()
    cart.add(_product(price=1000), 2)
    cart.set_global_discount(1000)
    assert cart.net_cents() == 1000
    assert cart.total_cents(16) == 1160


def test_total_with_tax():
    cart = Cart()
    cart.add(_product(price=10000), 1)
    assert cart.tax_cents(16) == 1600
    assert cart.total_cents(16) == 11600


def test_clear():
    cart = Cart()
    cart.add(_product(), 1)
    cart.clear()
    assert cart.is_empty()
    assert cart.global_discount_cents == 0
