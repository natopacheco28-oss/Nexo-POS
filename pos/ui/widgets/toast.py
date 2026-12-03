"""Toast de notificaciones con animación breve (aparición/desvanecimiento)."""

from __future__ import annotations

from PySide6.QtCore import Property, QPropertyAnimation, Qt
from PySide6.QtGui import QPainter, QPen
from PySide6.QtWidgets import QWidget

from ..design_system.tokens import LIGHT_TOKENS, DesignTokens


class Toast(QWidget):
    """Aviso temporal que aparece y desaparece con animación ease-out.

    Uso: se crea, se posiciona y se show; tras ``duration_ms`` se oculta.
    """

    def __init__(
        self,
        message: str,
        kind: str = "info",
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._tokens = LIGHT_TOKENS
        self._message = message
        self._kind = kind
        self._visible = 0.0
        self._animation = QPropertyAnimation(self, b"visibleLevel", self)
        self._animation.setDuration(self._tokens.motion.fast_ms)
        self._animation.setEasingCurve(Qt.EasingCurve.OutCubic)
        self._animation.setStartValue(0.0)
        self._animation.setEndValue(1.0)
        self._hide_timer = None
        self.set_tokens(LIGHT_TOKENS)

    def set_tokens(self, tokens: DesignTokens) -> None:
        """Cambia los tokens."""
        self._tokens = tokens
        self.update()

    def _visibleLevel(self) -> float:
        return self._visible

    def set_visibleLevel(self, value: float) -> None:
        self._visible = value
        self.update()

    visibleLevel = Property(float, _visibleLevel, set_visibleLevel)

    def show_toast(self, duration_ms: int = 2200) -> None:
        """Muestra el toast con animación y lo oculta tras ``duration_ms``."""
        self.raise_()
        self._animation.setDirection(QPropertyAnimation.Direction.Forward)
        self._animation.start()
        self._hide_timer = self.startTimer(duration_ms)

    def timerEvent(self, event) -> None:  # noqa: N802
        if self._hide_timer is not None:
            self.killTimer(self._hide_timer)
            self._hide_timer = None
            self._animation.setDirection(QPropertyAnimation.Direction.Reverse)
            self._animation.start()
        super().timerEvent(event)

    def _kind_color(self):
        c = self._tokens.colors
        return {
            "info": c.accent,
            "success": c.success,
            "warning": c.warning,
            "error": c.error,
        }.get(self._kind, c.accent)

    def _kind_soft(self):
        c = self._tokens.colors
        return {
            "info": c.accent_soft,
            "success": c.success_soft,
            "warning": c.warning_soft,
            "error": c.error_soft,
        }.get(self._kind, c.accent_soft)

    def render_to(self, painter: QPainter) -> None:
        c = self._tokens.colors
        s = self._tokens.spacing
        r = self._tokens.radius
        t = self._tokens.type

        painter.setOpacity(self._visible)
        painter.setPen(QPen(self._kind_color().q(), 1))
        painter.setBrush(self._kind_soft().q())
        painter.drawRoundedRect(self.rect(), r.sm, r.sm)

        # Indicador lateral
        painter.setBrush(self._kind_color().q())
        painter.drawRoundedRect(self.rect().adjusted(0, s.sm, 4, -s.sm), r.sm // 2, r.sm // 2)

        font = painter.font()
        font.setPixelSize(t.base)
        font.setBold(True)
        painter.setPen(c.text.q())
        painter.drawText(
            self.rect().adjusted(s.md + s.md, 0, -s.sm, 0),
            Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft,
            self._message,
        )
