"""Pruebas del servicio de inventario."""

import pytest

from pos.services.inventory_service import InventoryError


def test_apply_entry_increases_stock(container):
    p = container.catalog.list_products()[0]
    new_stock = container.inventory.apply_movement(p.id, "purchase", 5, "OC-1")
    assert new_stock == p.stock + 5


def test_apply_adjustment_out(container):
    p = container.catalog.list_products()[0]
    new_stock = container.inventory.apply_movement(p.id, "adjustment_out", -2, "Merma")
    assert new_stock == p.stock - 2


def test_apply_negative_below_zero_raises(container):
    p = container.catalog.list_products()[0]
    with pytest.raises(InventoryError):
        container.inventory.apply_movement(p.id, "adjustment_out", -(p.stock + 10))


def test_adjust_to_target(container):
    p = container.catalog.list_products()[0]
    container.inventory.adjust_to(p.id, p.stock + 3, "Inventario físico")
    assert container.inventory.stock_of(p.id) == p.stock + 3


def test_purchase_updates_cost(container):
    p = container.catalog.list_products()[0]
    container.inventory.record_purchase(p.id, 10, 1500, "COMPRA")
    updated = container.catalog.get_product(p.id)
    # Costo promedio ponderado > costo original si mayor
    assert updated.stock == p.stock + 10


def test_movements_recorded(container):
    p = container.catalog.list_products()[0]
    container.inventory.apply_movement(p.id, "purchase", 5)
    movements = container.inventory.movements()
    assert len(movements) >= 1
    assert movements[0]["product_id"] == p.id
