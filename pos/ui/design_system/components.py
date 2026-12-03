"""Componentes base del sistema de diseño, dibujados con QPainter.

Todo widget custom hereda de ``PaintedWidget``, que maneja antialiasing,
soporte HiDPI y caché de pixmaps por tamaño y DPI.
"""

from __future__ import annotations

from typing import ClassVar

from PySide6.QtCore import Property, QPropertyAnimation, QSize, Qt
from PySide6.QtGui import QPainter, QPixmap
from PySide6.QtWidgets import QFrame, QPushButton, QWidget

from .tokens import LIGHT_TOKENS, DesignTokens


class PaintedWidget(QWidget):
    """Widget base dibujado con QPainter con antialiasing y caché de pixmaps.

    Los subclase implementan ``paint_event`` usando ``self.painter()``.
    La caché evita redibujar en cada frame para mantener 60 fps.
    """

    _cache: ClassVar[dict] = {}

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tokens: DesignTokens = LIGHT_TOKENS
        self._pixmap_cache: dict[tuple, QPixmap] = {}
        self.setAttribute(Qt.WA_OpaquePaintEvent, False)
        self.setAttribute(Qt.WA_TranslucentBackground, True)
        self._hover = False
        self._pressed = False

    def set_tokens(self, tokens: DesignTokens) -> None:
        """Cambia el conjunto de tokens (para tema oscuro en caliente)."""
        self._tokens = tokens
        self._pixmap_cache.clear()
        self.update()

    @property
    def tokens(self) -> DesignTokens:
        """Tokens activos."""
        return self._tokens

    def get_pixmap(self, key: tuple, painter: QPainter) -> QPixmap:
        """Obtiene un pixmap cacheado para el tamaño actual y DPI.

        Args:
            key: Tupla identificadora (p. ej. ("product_card", w, h, dpi)).
            painter: Pintor usado para renderizar el pixmap.

        Retorna:
            Pixmap renderizado y cacheado.
        """
        if key not in self._pixmap_cache:
            pixmap = QPixmap(self.size())
            pixmap.setDevicePixelRatio(self.devicePixelRatioF())
            p = QPainter(pixmap)
            p.setRenderHint(QPainter.Antialiasing, True)
            p.setRenderHint(QPainter.TextAntialiasing, True)
            self.render_to(p)
            p.end()
            self._pixmap_cache[key] = pixmap
        return self._pixmap_cache[key]

    def render_to(self, painter: QPainter) -> None:
        """Método que implementan los subclase para dibujar.

        Los subclase sobrescriben este método; la implementación base no
        pinta nada.
        """

    def paintEvent(self, event) -> None:  # noqa: N802 - firma de Qt
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.TextAntialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        self.render_to(painter)
        painter.end()

    def clear_cache(self) -> None:
        """Limpia la caché de pixmaps."""
        self._pixmap_cache.clear()
        self.update()


class Surface(QFrame):
    """Tarjeta de superficie con sombra suave, dibujada con QPainter."""

    def __init__(self, title: str | None = None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._tokens = LIGHT_TOKENS
        self._title = title
        self.setObjectName("Surface")
        self._pixmap_cache: dict = {}
        self._animation = QPropertyAnimation(self, b"shadowOpacity", self)
        self._shadow_opacity = 1.0
        self._animation.setDuration(self._tokens.motion.base_ms)
        self._animation.setEasingCurve(Qt.EasingCurve.OutCubic)

    def set_tokens(self, tokens: DesignTokens) -> None:
        """Cambia los tokens y limpia caché."""
        self._tokens = tokens
        self._pixmap_cache.clear()
        self.update()

    def _shadowOpacity(self) -> float:
        return self._shadow_opacity

    def set_shadowOpacity(self, value: float) -> None:
        self._shadow_opacity = value
        self.update()

    shadowOpacity = Property(float, _shadowOpacity, set_shadowOpacity)

    def render_to(self, painter: QPainter) -> None:
        c = self._tokens.colors
        s = self._tokens.shadow
        painter.setPen(Qt.PenStyle.NoPen)
        # Sombra de dos capas
        offset, blur, alpha = s.md
        painter.setBrush(self._make_color(c.text_muted.hex, int(40 * self._shadow_opacity)))
        painter.drawRoundedRect(
            self.rect().adjusted(offset, offset, -offset - blur, -offset - blur),
            self._tokens.radius.md,
            self._tokens.radius.md,
        )
        painter.setBrush(self._tokens.colors.surface.q())
        painter.drawRoundedRect(self.rect(), self._tokens.radius.md, self._tokens.radius.md)
        painter.setPen(self._make_pen(c.border.hex))
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawRoundedRect(self.rect(), self._tokens.radius.md, self._tokens.radius.md)

    def paintEvent(self, event) -> None:  # noqa: N802
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        self.render_to(painter)
        painter.end()

    @staticmethod
    def _make_color(hex_color: str, alpha: int):
        from PySide6.QtGui import QColor

        c = QColor(hex_color)
        c.setAlpha(alpha)
        return c

    @staticmethod
    def _make_pen(hex_color: str):
        from PySide6.QtGui import QColor, QPen

        pen = QPen(QColor(hex_color))
        pen.setWidth(1)
        return pen


class PrimaryButton(QPushButton):
    """Botón de acción principal con animación de hover y acento pintado."""

    def __init__(self, text: str, parent: QWidget | None = None) -> None:
        super().__init__(text, parent)
        self._tokens = LIGHT_TOKENS
        self.setObjectName("Primary")
        self._hover = False
        self._animation = QPropertyAnimation(self, b"hoverProgress", self)
        self._hover_progress = 0.0
        self._animation.setDuration(self._tokens.motion.fast_ms)
        self._animation.setEasingCurve(Qt.EasingCurve.OutCubic)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)

    def set_tokens(self, tokens: DesignTokens) -> None:
        """Cambia los tokens."""
        self._tokens = tokens
        self.update()

    def _hoverProgress(self) -> float:
        return self._hover_progress

    def set_hoverProgress(self, value: float) -> None:
        self._hover_progress = value
        self.update()

    hoverProgress = Property(float, _hoverProgress, set_hoverProgress)

    def enterEvent(self, event) -> None:  # noqa: N802
        if not self.isEnabled():
            return
        self._animation.setDirection(QPropertyAnimation.Forward)
        self._animation.start()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:  # noqa: N802
        self._animation.setDirection(QPropertyAnimation.Reverse)
        self._animation.start()
        super().leaveEvent(event)

    def sizeHint(self) -> QSize:
        """Sugerencia de tamaño con altura mínima táctil de 44 px."""
        size = super().sizeHint()
        return QSize(size.width(), max(44, size.height()))
