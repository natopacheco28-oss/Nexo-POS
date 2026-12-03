"""Tarjeta de producto dibujada con QPainter (caché de pixmaps por DPI)."""

from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, Qt, Signal
from PySide6.QtGui import QPainter, QPen

from ...domain.models import Product
from ...domain.money import format_money
from ..design_system.components import PaintedWidget
from ..design_system.tokens import LIGHT_TOKENS


class ProductCard(PaintedWidget):
    """Tarjeta visual de un producto para la rejilla de venta.

    Dibuja fondo, nombre, SKU, precio y badge de stock mínimo. Usa caché
    de pixmaps para mantener rendimiento con miles de productos.
    """

    clicked = Signal(object)
    double_clicked = Signal(object)

    def __init__(self, product: Product, parent=None) -> None:
        super().__init__(parent)
        self._tokens = LIGHT_TOKENS
        self._product = product
        self._hover = False
        self._pressed = False
        self._selection = False
        self.setFixedHeight(132)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._animation = QPropertyAnimation(self, b"hoverLevel", self)
        self._animation.setDuration(self._tokens.motion.fast_ms)
        self._animation.setEasingCurve(Qt.EasingCurve.OutCubic)
        self._hover_level = 0.0

    @property
    def product(self) -> Product:
        return self._product

    def set_product(self, product: Product) -> None:
        """Actualiza el producto mostrado."""
        self._product = product
        self.clear_cache()
        self.update()

    def _hoverLevel(self) -> float:
        return self._hover_level

    def set_hoverLevel(self, value: float) -> None:
        self._hover_level = value
        self.update()

    hoverLevel = Property(float, _hoverLevel, set_hoverLevel)

    def enterEvent(self, event) -> None:  # noqa: N802
        self._animation.setDirection(QPropertyAnimation.Direction.Forward)
        self._animation.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._animation.setDirection(QPropertyAnimation.Direction.Reverse)
        self._animation.start()
        super().leaveEvent(event)

    def set_selected(self, selected: bool) -> None:
        """Marca la tarjeta como seleccionada."""
        self._selection = selected
        self.update()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self._pressed = True
            self.update()
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        was_pressed = self._pressed
        self._pressed = False
        if was_pressed and event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit(self)
        super().mouseReleaseEvent(event)

    def mouseDoubleClickEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            self.double_clicked.emit(self)
        super().mouseDoubleClickEvent(event)

    def render_to(self, painter: QPainter) -> None:
        c = self._tokens.colors
        s = self._tokens.spacing
        r = self._tokens.radius
        t = self._tokens.type

        w, h = self.width(), self.height()
        inset = s.sm
        radius = r.sm

        # Fondo con hover animado
        if self._selection:
            base = c.accent_soft.q()
            base.setAlpha(255)
        elif self._hover_level > 0:
            base = c.surface.q()
            base.setAlpha(255 - int(60 * (1 - self._hover_level)))
            acc = c.accent.q()
            acc.setAlpha(int(120 * self._hover_level))
        else:
            base = c.surface.q()

        painter.setPen(QPen(c.border.q(), 1))
        painter.setBrush(base)
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), radius, radius)

        if self._hover_level > 0 and not self._selection:
            painter.setBrush(c.accent.q())
            painter.setOpacity(0.08 * self._hover_level)
            painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), radius, radius)
            painter.setOpacity(1.0)

        # Nombre del producto
        font = painter.font()
        font.setPixelSize(t.base)
        font.setBold(True)
        painter.setPen(c.text.q())
        painter.drawText(
            self.rect().adjusted(inset, inset, -inset, -inset),
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
            self._product.name,
        )

        # SKU + unidad
        font.setPixelSize(t.xs)
        font.setBold(False)
        painter.setPen(c.text_muted.q())
        painter.drawText(
            self.rect().adjusted(inset, inset + 26, -inset, -inset),
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft,
            f"{self._product.sku}  •  {self._product.unit}",
        )

        # Precio
        font.setPixelSize(t.md)
        font.setBold(True)
        painter.setPen(c.accent.q())
        painter.drawText(
            self.rect().adjusted(inset, h - s.xl, -inset, -inset),
            Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft,
            format_money(self._product.price_cents),
        )

        # Badge de stock mínimo
        if self._product.needs_restock:
            painter.setBrush(c.warning_soft.q())
            painter.setPen(QPen(c.warning.q(), 1))
            painter.drawRoundedRect(
                self.rect().adjusted(w - inset - 70, inset, -inset, inset + 22), 6, 6
            )
            font.setPixelSize(t.xs)
            painter.setPen(c.warning.q())
            painter.drawText(
                self.rect().adjusted(w - inset - 66, inset, -inset, inset + 22),
                Qt.AlignmentFlag.AlignCenter,
                "Stock bajo",
            )

        # Badge de stock cero (no disponible)
        if self._product.stock <= 0:
            painter.setBrush(c.error_soft.q())
            painter.setPen(QPen(c.error.q(), 1))
            painter.drawRoundedRect(
                self.rect().adjusted(inset, h - inset - 24, inset + 80, h - inset), 6, 6
            )
            font.setPixelSize(t.xs)
            painter.setPen(c.error.q())
            painter.drawText(
                self.rect().adjusted(inset, h - inset - 24, inset + 80, h - inset),
                Qt.AlignmentFlag.AlignCenter,
                "Agotado",
            )
