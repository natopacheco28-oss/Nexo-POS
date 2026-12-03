"""Pantalla de caja: apertura, corte X, corte Z y diferencia."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...app.container import AppContainer
from ...domain.money import format_money, to_cents
from ..design_system.components import PrimaryButton, Surface
from ..widgets.toast import Toast


class CashScreen(QWidget):
    """Pantalla de gestión de turnos de caja y cortes."""

    def __init__(self, container: AppContainer, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.container = container
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Estado del turno
        self.status_label = QLabel("Caja cerrada")
        self.status_label.setObjectName("Heading")
        layout.addWidget(self.status_label)

        # Acciones principales
        actions = QHBoxLayout()
        open_btn = PrimaryButton("Abrir caja")
        open_btn.clicked.connect(self._open_cash)
        actions.addWidget(open_btn)

        entry_btn = QPushButton("Entrada / retiro")
        entry_btn.clicked.connect(self._cash_movement)
        actions.addWidget(entry_btn)

        cut_x_btn = QPushButton("Corte X")
        cut_x_btn.setObjectName("Ghost")
        cut_x_btn.clicked.connect(self._cut_x)
        actions.addWidget(cut_x_btn)

        close_btn = PrimaryButton("Cerrar caja (Corte Z)")
        close_btn.clicked.connect(self._close_cash)
        actions.addWidget(close_btn)
        layout.addLayout(actions)

        # Detalle del turno
        detail = Surface("Estado de caja")
        dl = QVBoxLayout(detail)
        dl.setContentsMargins(16, 12, 16, 12)
        dl.setSpacing(8)

        self.expected_label = QLabel("Esperado: —")
        self.counted_label = QLabel("Contado: —")
        self.diff_label = QLabel("Diferencia: —")
        self.diff_label.setObjectName("Heading")
        dl.addWidget(self.expected_label)
        dl.addWidget(self.counted_label)
        dl.addWidget(self.diff_label)
        layout.addWidget(detail)

        self.toast = Toast("")
        self.toast.hide()
        self._refresh()

    def _refresh(self) -> None:
        """Actualiza el estado de la caja."""
        session = self.container.cash.current()
        if session:
            self.status_label.setText("Caja ABIERTA")
            expected = self.container.cash.expected_cents()
            self.expected_label.setText(f"Esperado: {format_money(expected)}")
            self.counted_label.setText("Contado: — (al cerrar)")
            self.diff_label.setText("Diferencia: —")
        else:
            self.status_label.setText("Caja cerrada")
            self.expected_label.setText("Esperado: —")
            self.counted_label.setText("Contado: —")
            self.diff_label.setText("Diferencia: —")

    def _open_cash(self) -> None:
        if self.container.cash.current():
            self._show_toast("Ya hay una caja abierta", "warning")
            return
        amount, ok = self._prompt_amount("Abrir caja", "Fondo inicial (MXN)")
        if ok:
            try:
                self.container.cash.open(to_cents(amount))
                self._show_toast("Caja abierta", "success")
                self._refresh()
            except Exception as exc:
                self._show_toast(str(exc), "error")

    def _cash_movement(self) -> None:
        if not self.container.cash.current():
            self._show_toast("Primero abre una caja", "warning")
            return
        from PySide6.QtWidgets import QInputDialog

        kind, ok = QInputDialog.getItem(self, "Movimiento", "Tipo", ["Entrada", "Retiro"], 0, False)
        if not ok:
            return
        amount, ok = self._prompt_amount("Movimiento", "Importe (MXN)")
        if not ok:
            return
        desc, ok = self._prompt_text("Movimiento", "Descripción")
        if not ok:
            return
        try:
            cents = to_cents(amount)
            if kind == "Retiro":
                self.container.cash.add_withdrawal(cents, desc)
            else:
                self.container.cash.add_entry(cents, desc)
            self._show_toast("Movimiento registrado", "success")
            self._refresh()
        except Exception as exc:
            self._show_toast(str(exc), "error")

    def _cut_x(self) -> None:
        if not self.container.cash.current():
            self._show_toast("Primero abre una caja", "warning")
            return
        info = self.container.cash.cut_x()
        self._show_toast(
            f"Corte X · Esperado {format_money(info['expected_cents'])} · "
            f"{info['movement_count']} movimientos",
            "info",
        )

    def _close_cash(self) -> None:
        if not self.container.cash.current():
            self._show_toast("No hay caja abierta", "warning")
            return
        amount, ok = self._prompt_amount("Cierre de caja", "Efectivo contado (MXN)")
        if not ok:
            return
        try:
            closed = self.container.cash.close(to_cents(amount))
            diff = closed.difference_cents or 0
            kind = "success" if diff == 0 else ("error" if diff < 0 else "warning")
            self._show_toast(
                f"Caja cerrada · Esperado {format_money(closed.expected_cents)} · "
                f"Diferencia {format_money(diff)}",
                kind,
            )
            self._refresh()
        except Exception as exc:
            self._show_toast(str(exc), "error")

    def _prompt_amount(self, title: str, label: str):
        """Muestra un diálogo de importe numérico."""
        from PySide6.QtWidgets import QInputDialog

        value, ok = QInputDialog.getDouble(self, title, label, 0.0, 0.0, 99999999, 2)
        return value, ok

    def _prompt_text(self, title: str, label: str):
        """Muestra un diálogo de texto."""
        from PySide6.QtWidgets import QInputDialog

        value, ok = QInputDialog.getText(self, title, label)
        return value, ok

    def _show_toast(self, message: str, kind: str = "info") -> None:
        self.toast._message = message
        self.toast._kind = kind
        self.toast.adjustSize()
        self.toast.move(self.width() - self.toast.width() - 16, 16)
        self.toast.show()
        self.toast.show_toast()
