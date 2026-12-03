"""Panel del ticket de venta (carrito) con partidas editables."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QWidget

from ...domain.money import format_money
from ...services.cart import Cart
from ..design_system.tokens import LIGHT_TOKENS


class TicketView(QWidget):
    """Panel lateral que muestra las partidas del carrito.

    Muestra nombre, cantidad editable, importe y totales. Dibujado con
    QPainter para mantener control visual sobre separadores y totales.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tokens = LIGHT_TOKENS
        self._cart: Cart | None = None
        self._rate_percent = 16

    def set_cart(self, cart: Cart, rate_percent: int = 16) -> None:
        """Actualiza el carrito a mostrar."""
        self._cart = cart
        self._rate_percent = rate_percent
        self.update()

    def render_to(self, painter: QPainter) -> None:
        c = self._tokens.colors
        s = self._tokens.spacing
        t = self._tokens.type
        r = self._tokens.radius

        # Fondo
        painter.setPen(QPen(c.border.q(), 1))
        painter.setBrush(c.surface_alt.q())
        painter.drawRoundedRect(self.rect(), r.sm, r.sm)

        if self._cart is None or self._cart.is_empty():
            font = painter.font()
            font.setPixelSize(t.base)
            painter.setPen(c.text_muted.q())
            painter.drawText(
                self.rect(), Qt.AlignmentFlag.AlignCenter, "Agrega productos al ticket"
            )
            return

        top = s.sm
        line_h = 44
        # Encabezado
        font = painter.font()
        font.setPixelSize(t.md)
        font.setBold(True)
        painter.setPen(c.text.q())
        painter.drawText(
            self.rect().adjusted(s.md, top, -s.md, top + 24), Qt.AlignmentFlag.AlignLeft, "TICKET"
        )

        top += 36
        for item in self._cart.items:
            name = item.product.name
            painter.setPen(c.text.q())
            font.setPixelSize(t.base)
            font.setBold(True)
            painter.drawText(
                self.rect().adjusted(s.md, top, -s.md * 6, top + 18),
                Qt.AlignmentFlag.AlignLeft,
                name,
            )

            painter.setPen(c.text_secondary.q())
            font.setPixelSize(t.xs)
            font.setBold(False)
            qty_text = f"x{item.quantity}"
            painter.drawText(
                self.rect().adjusted(-s.md, top, -s.md * 2, top + 18),
                Qt.AlignmentFlag.AlignRight,
                qty_text,
            )

            painter.setPen(c.text.q())
            font.setPixelSize(t.sm)
            painter.drawText(
                self.rect().adjusted(s.md, top + 18, -s.md, top + 36),
                Qt.AlignmentFlag.AlignLeft,
                format_money(item.line_net_cents),
            )

            top += line_h

        # Separador
        top += s.sm
        painter.setPen(QPen(c.border.q(), 1))
        painter.drawLine(s.md, top, self.width() - s.md, top)
        top += s.md

        # Descuento global
        if self._cart.global_discount_cents > 0:
            painter.setPen(c.text_secondary.q())
            font.setPixelSize(t.sm)
            painter.drawText(
                self.rect().adjusted(s.md, top, -s.md * 2, top + 18),
                Qt.AlignmentFlag.AlignLeft,
                f"Descuento: {format_money(self._cart.global_discount_cents)}",
            )
            painter.setPen(c.warning.q())
            painter.drawText(
                self.rect().adjusted(-s.md, top, -s.md, top + 18),
                Qt.AlignmentFlag.AlignRight,
                format_money(self._cart.global_discount_cents),
            )
            top += 22

        # Total
        painter.setPen(c.text.q())
        font.setPixelSize(t.md)
        font.setBold(True)
        painter.drawText(
            self.rect().adjusted(s.md, top, -s.md * 2, top + 28),
            Qt.AlignmentFlag.AlignLeft,
            "TOTAL",
        )
        painter.setPen(c.accent.q())
        font.setPixelSize(t.lg)
        painter.drawText(
            self.rect().adjusted(-s.md, top, -s.md, top + 28),
            Qt.AlignmentFlag.AlignRight,
            format_money(self._cart.total_cents(self._rate_percent)),
        )
