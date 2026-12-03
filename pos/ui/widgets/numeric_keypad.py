"""Teclado numérico táctil dibujado con QPainter."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..design_system.tokens import LIGHT_TOKENS


class NumericKeypad(QWidget):
    """Teclado numérico con teclas de 0-9, punto, eliminar y confirmar.

    Diseñado para uso táctil con objetivos de mínimo 44 px y retroalimentación
    visual de presión.
    """

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tokens = LIGHT_TOKENS
        self._pressed_key: str | None = None
        self._callback = None
        self.setMinimumHeight(220)

    def set_callback(self, callback) -> None:
        """Define la función a ejecutar al pulsar una tecla."""
        self._callback = callback

    def _key_rect(self, index: int) -> tuple[int, int, int, int]:
        """Retorna el rectángulo de la tecla dada (índice de fila/col lineal)."""
        cols = 3
        rows = 4
        margin = self._tokens.spacing.sm
        w = (self.width() - 2 * margin) / cols
        h = (self.height() - 2 * margin) / rows
        r, c = divmod(index, cols)
        x = margin + c * w
        y = margin + r * h
        return int(x), int(y), int(w - margin), int(h - margin)

    _KEYS = ["7", "8", "9", "4", "5", "6", "1", "2", "3", ".", "0", "⌫"]

    def render_to(self, painter: QPainter) -> None:
        c = self._tokens.colors
        r = self._tokens.radius
        t = self._tokens.type

        for i, key in enumerate(self._KEYS):
            x, y, w, h = self._key_rect(i)
            is_pressed = self._pressed_key == key
            painter.setPen(QPen(c.border.q(), 1))
            if is_pressed:
                painter.setBrush(c.accent_soft.q())
            else:
                painter.setBrush(c.surface.q())
            painter.drawRoundedRect(x, y, w, h, r.sm, r.sm)
            font = painter.font()
            font.setPixelSize(t.lg)
            font.setBold(True)
            painter.setPen(c.text.q())
            painter.drawText(x, y, w, h, Qt.AlignmentFlag.AlignCenter, key)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        self.render_to(painter)
        painter.end()

    def mousePressEvent(self, event) -> None:  # noqa: N802
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            for i, key in enumerate(self._KEYS):
                x, y, w, h = self._key_rect(i)
                if x <= pos.x() <= x + w and y <= pos.y() <= y + h:
                    self._pressed_key = key
                    self.update()
                    break
        super().mousePressEvent(event)

    def mouseReleaseEvent(self, event) -> None:  # noqa: N802
        if self._pressed_key:
            if self._callback:
                self._callback(self._pressed_key)
            self._pressed_key = None
            self.update()
        super().mouseReleaseEvent(event)
