"""Servicio de catálogo: productos y categorías."""

from __future__ import annotations

from ..data.database import Database
from ..data.repositories import DatabaseSession
from ..domain.models import Product
from ..domain.money import normalize_cents, to_cents


class CatalogError(Exception):
    """Error de operación del catálogo."""


class CatalogService:
    """Gestiona productos y categorías con validación de datos."""

    def __init__(self, repo: DatabaseSession, db: Database) -> None:
        self.repo = repo
        self.db = db

    def list_products(self, search: str = "", category_id: int | None = None) -> list[Product]:
        """Lista productos con filtros."""
        return self.repo.products.list_active(search=search, category_id=category_id)

    def search_instant(self, term: str) -> list[Product]:
        """Búsqueda rápida para UI (lista limitada)."""
        return self.repo.products.list_active(search=term)

    def get_product(self, product_id: int) -> Product | None:
        """Obtiene un producto."""
        return self.repo.products.get(product_id)

    def find_by_barcode(self, barcode: str) -> Product | None:
        """Busca por código de barras (escaneo)."""
        return self.repo.products.find_by_barcode(barcode)

    def low_stock(self) -> list[Product]:
        """Productos con stock mínimo."""
        return self.repo.products.list_low_stock()

    def save_product(self, product: Product) -> int:
        """Crea o actualiza un producto.

        Args:
            product: Modelo validado.

        Retorna:
            Id del producto guardado.
        """
        product.cost_cents = normalize_cents(product.cost_cents)
        product.price_cents = normalize_cents(product.price_cents)
        if product.id:
            self.repo.products.update(product)
            self.db.log("Producto actualizado", product.sku)
            return product.id
        new_id = self.repo.products.create(product)
        if product.stock > 0:
            self.repo.inventory.add_movement(
                new_id, "opening", product.stock, reference="Alta", notes="Existencia inicial"
            )
        self.db.log("Producto creado", product.sku)
        return new_id

    def list_categories(self) -> list[dict]:
        """Lista categorías."""
        return self.repo.categories.list_all()

    def create_category(self, name: str, icon: str | None = None, sort_order: int = 0) -> int:
        """Crea una categoría."""
        category_id = self.repo.categories.create(name, icon, sort_order)
        self.db.log("Categoría creada", name)
        return category_id

    def to_cents_from_input(self, value: str | int | float) -> int:
        """Convierte un valor de entrada a centavos."""
        return to_cents(value)
