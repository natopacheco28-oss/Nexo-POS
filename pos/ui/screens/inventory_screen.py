"""Pantalla de inventario: entradas, ajustes y merma."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLineEdit,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ...app.container import AppContainer
from ..design_system.components import PrimaryButton
from ..widgets.toast import Toast


class MovementDialog(QDialog):
    """Diálogo para registrar un movimiento de inventario."""

    def __init__(self, products, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Movimiento de inventario")
        form = QFormLayout(self)

        self.product = QComboBox()
        for p in products:
            self.product.addItem(f"{p.name} (stock {p.stock})", p.id)
        form.addRow("Producto", self.product)

        self.kind = QComboBox()
        self.kind.addItems(["Entrada", "Ajuste al alza", "Ajuste a la baja", "Existencia inicial"])
        form.addRow("Tipo", self.kind)

        self.quantity = QSpinBox()
        self.quantity.setRange(1, 999999)
        self.quantity.setValue(1)
        form.addRow("Cantidad", self.quantity)

        self.reference = QLineEdit()
        self.reference.setPlaceholderText("Referencia opcional")
        form.addRow("Referencia", self.reference)

        self.notes = QLineEdit()
        self.notes.setPlaceholderText("Motivo o nota")
        form.addRow("Notas", self.notes)

        btn = QPushButton("Aplicar")
        btn.setObjectName("Primary")
        btn.clicked.connect(self.accept)
        form.addRow(btn)

    def data(self) -> dict:
        """Retorna los datos del movimiento."""
        return {
            "product_id": self.product.currentData(),
            "kind": self.kind.currentText(),
            "quantity": self.quantity.value(),
            "reference": self.reference.text().strip(),
            "notes": self.notes.text().strip(),
        }


class InventoryScreen(QWidget):
    """Pantalla de control de inventario y trazabilidad."""

    def __init__(self, container: AppContainer, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.container = container
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        bar = QHBoxLayout()
        self.filter = QLineEdit()
        self.filter.setPlaceholderText("Filtrar movimientos...")
        self.filter.textChanged.connect(self._refresh)
        bar.addWidget(self.filter, 1)

        move_btn = PrimaryButton("＋ Movimiento")
        move_btn.clicked.connect(self._new_movement)
        bar.addWidget(move_btn)
        layout.addLayout(bar)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["Fecha", "SKU", "Producto", "Tipo", "Cantidad", "Referencia", "Notas"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)

        self.toast = Toast("")
        self.toast.hide()
        self._refresh()

    def _refresh(self) -> None:
        """Carga los movimientos recientes."""
        movements = self.container.inventory.movements(limit=500)
        self.table.setRowCount(len(movements))
        for i, m in enumerate(movements):
            values = [
                m["created_at"],
                m["sku"],
                m["name"],
                m["kind"],
                str(m["quantity"]),
                m["reference"] or "",
                m["notes"] or "",
            ]
            for j, v in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(str(v)))

    def _new_movement(self) -> None:
        products = self.container.catalog.list_products()
        if not products:
            self._show_toast("Registra productos primero", "warning")
            return
        dialog = MovementDialog(products, self)
        if dialog.exec():
            data = dialog.data()
            kind_map = {
                "Entrada": "purchase",
                "Ajuste al alza": "adjustment_in",
                "Ajuste a la baja": "adjustment_out",
                "Existencia inicial": "opening",
            }
            quantity = data["quantity"]
            if data["kind"] == "Ajuste a la baja":
                quantity = -quantity
            try:
                self.container.inventory.apply_movement(
                    data["product_id"],
                    kind_map[data["kind"]],
                    quantity,
                    data["reference"],
                    data["notes"],
                )
                self._show_toast("Movimiento registrado", "success")
                self._refresh()
            except Exception as exc:
                self._show_toast(str(exc), "error")

    def _show_toast(self, message: str, kind: str = "info") -> None:
        self.toast._message = message
        self.toast._kind = kind
        self.toast.adjustSize()
        self.toast.move(self.width() - self.toast.width() - 16, 16)
        self.toast.show()
        self.toast.show_toast()
