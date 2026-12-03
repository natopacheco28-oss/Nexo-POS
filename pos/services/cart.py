"""Carruto de compra: gestión en memoria del ticket en curso."""

from __future__ import annotations

from dataclasses import dataclass, field

from ..domain.models import Product
from ..domain.money import to_cents


@dataclass
class CartItem:
    """Partida del carrito en curso."""

    product: Product
    quantity: int = 1
    discount_cents: int = 0

    @property
    def line_total_cents(self) -> int:
        """Total bruto de la partida."""
        return self.product.price_cents * self.quantity

    @property
    def line_net_cents(self) -> int:
        """Total de la partida tras descuento."""
        return max(0, self.line_total_cents - self.discount_cents)


@dataclass
class Cart:
    """Carruto de venta con descuentos globales y cálculo de totales."""

    items: list[CartItem] = field(default_factory=list)
    global_discount_cents: int = 0

    def add(self, product: Product, quantity: int = 1) -> CartItem:
        """Agrega o incrementa un producto. Ajusta cantidad al stock disponible."""
        existing = next((i for i in self.items if i.product.id == product.id), None)
        if existing:
            existing.quantity = min(existing.quantity + quantity, product.stock)
        else:
            self.items.append(CartItem(product=product, quantity=min(quantity, product.stock)))
        return self.items[-1]

    def remove(self, product_id: int) -> None:
        """Elimina una partida del carrito."""
        self.items = [i for i in self.items if i.product.id != product_id]

    def set_quantity(self, product_id: int, quantity: int) -> None:
        """Fija la cantidad de una partida, limitada al stock."""
        for item in self.items:
            if item.product.id == product_id:
                item.quantity = max(0, min(quantity, item.product.stock))
                return

    def set_line_discount(self, product_id: int, discount_cents: int) -> None:
        """Asigna un descuento por partida."""
        for item in self.items:
            if item.product.id == product_id:
                item.discount_cents = max(0, min(discount_cents, item.line_total_cents))
                return

    def set_global_discount(self, discount_cents: int) -> None:
        """Asigna un descuento global del ticket."""
        self.global_discount_cents = max(0, min(discount_cents, self.subtotal_cents()))

    def clear(self) -> None:
        """Vacía el carrito."""
        self.items.clear()
        self.global_discount_cents = 0

    def subtotal_cents(self) -> int:
        """Suma de totales brutos por partida."""
        return sum(i.line_total_cents for i in self.items)

    def item_discounts_cents(self) -> int:
        """Suma de descuentos por partida."""
        return sum(i.discount_cents for i in self.items)

    def net_cents(self) -> int:
        """Subtotal menos descuentos de partida y global."""
        return max(
            0, self.subtotal_cents() - self.item_discounts_cents() - self.global_discount_cents
        )

    def tax_cents(self, rate_percent: int = 16) -> int:
        """IVA sobre la base neta (porcentaje configurable)."""
        tax = (self.net_cents() * rate_percent) // 100
        return min(tax, self.net_cents())

    def total_cents(self, rate_percent: int = 16) -> int:
        """Total a cobrar."""
        return self.net_cents() + self.tax_cents(rate_percent)

    def is_empty(self) -> bool:
        """Indica si el carrito no tiene partidas."""
        return not self.items

    def total_items(self) -> int:
        """Cantidad total de unidades."""
        return sum(i.quantity for i in self.items)

    def set_discount_from_text(self, text: str) -> None:
        """Asigna el descuento global desde un texto numérico."""
        self.set_global_discount(to_cents(text or "0"))
