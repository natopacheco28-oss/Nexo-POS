"""Servicio de inventario: entradas, ajustes y merma."""

from __future__ import annotations

from datetime import datetime

from ..data.database import Database
from ..data.repositories import DatabaseSession


class InventoryError(Exception):
    """Error de operación de inventario."""


class InventoryService:
    """Gestiona existencias con trazabilidad completa."""

    def __init__(self, repo: DatabaseSession, db: Database) -> None:
        self.repo = repo
        self.db = db

    def stock_of(self, product_id: int) -> int:
        """Retorna el stock actual de un producto."""
        product = self.repo.products.get(product_id)
        if not product:
            raise InventoryError("Producto no encontrado")
        return product.stock

    def apply_movement(
        self,
        product_id: int,
        kind: str,
        quantity: int,
        reference: str = "",
        notes: str = "",
    ) -> int:
        """Registra un movimiento y ajusta el stock.

        Args:
            product_id: Producto a ajustar.
            kind: Tipo de movimiento (purchase, adjustment_in, adjustment_out, opening).
            quantity: Cantidad con signo (positivo entrada, negativo salida).
            reference: Referencia opcional.
            notes: Notas opcionales.

        Retorna:
            Nuevo stock del producto.

        Levanta:
            InventoryError: Si el producto no existe o el ajuste genera stock negativo.
        """
        product = self.repo.products.get(product_id)
        if not product:
            raise InventoryError("Producto no encontrado")
        new_stock = product.stock + quantity
        if new_stock < 0:
            raise InventoryError(
                f"Stock insuficiente para ajuste de {quantity} unidades (actual {product.stock})"
            )
        self.repo.products.adjust_stock(product_id, quantity)
        self.repo.inventory.add_movement(product_id, kind, quantity, reference, notes)
        self.db.log("Movimiento inventario", f"{product.sku} {kind} {quantity}")
        return new_stock

    def adjust_to(self, product_id: int, target_stock: int, notes: str = "") -> int:
        """Ajusta el stock a un valor específico (merma/inventario físico).

        Retorna:
            La diferencia aplicada (con signo).
        """
        product = self.repo.products.get(product_id)
        if not product:
            raise InventoryError("Producto no encontrado")
        delta = target_stock - product.stock
        if delta == 0:
            return 0
        kind = "adjustment_in" if delta > 0 else "adjustment_out"
        return self.apply_movement(product_id, kind, delta, reference="Ajuste", notes=notes)

    def record_purchase(
        self,
        product_id: int,
        quantity: int,
        unit_cost_cents: int,
        reference: str = "",
    ) -> int:
        """Registra una entrada por compra y actualiza el costo.

        Retorna:
            Nuevo stock.
        """
        product = self.repo.products.get(product_id)
        if not product:
            raise InventoryError("Producto no encontrado")
        new_stock = product.stock + quantity
        self.repo.products.adjust_stock(product_id, quantity)
        self.repo.inventory.add_movement(
            product_id, "purchase", quantity, reference, "Recepción de compra"
        )
        # Actualizar costo promedio ponderado
        total_cost = (product.cost_cents * product.stock) + unit_cost_cents * quantity
        if new_stock > 0:
            with self.db.connect() as conn:
                conn.execute(
                    "UPDATE products SET cost_cents=?, updated_at=? WHERE id=?",
                    (
                        total_cost // new_stock,
                        datetime.now().isoformat(timespec="seconds"),
                        product_id,
                    ),
                )
        self.db.log("Compra recibida", f"{product.sku} x{quantity}")
        return new_stock

    def movements(self, limit: int = 200) -> list[dict]:
        """Lista movimientos recientes."""
        return self.repo.inventory.list_movements(limit)
