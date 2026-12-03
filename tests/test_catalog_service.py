"""Pruebas del servicio de catálogo."""

from pos.domain.models import Product


def test_search_instant(container):
    results = container.catalog.search_instant("agua")
    assert len(results) >= 1
    assert all("agua" in r.name.lower() or "agua" in r.sku.lower() for r in results)


def test_find_by_barcode(container):
    p = container.catalog.list_products()[0]
    # Insertar barcode si no tiene
    if not p.barcode:
        p.barcode = "7501000000999"
        container.catalog.save_product(p)
    found = container.catalog.find_by_barcode(p.barcode)
    assert found is not None
    assert found.id == p.id


def test_low_stock(container):
    # Forzar un producto a stock mínimo
    p = container.catalog.list_products()[0]
    p.stock = p.min_stock
    container.catalog.save_product(p)
    low = container.catalog.low_stock()
    assert any(x.id == p.id for x in low)


def test_save_and_update_product(container):
    p = Product(sku="TEST-001", name="Producto test", price_cents=1500, cost_cents=800, stock=10)
    pid = container.catalog.save_product(p)
    saved = container.catalog.get_product(pid)
    assert saved.sku == "TEST-001"
    saved.price_cents = 1700
    container.catalog.save_product(saved)
    assert container.catalog.get_product(pid).price_cents == 1700


def test_create_category(container):
    cat_id = container.catalog.create_category("Prueba", "🏷️")
    cats = container.catalog.list_categories()
    assert any(c["id"] == cat_id and c["name"] == "Prueba" for c in cats)
