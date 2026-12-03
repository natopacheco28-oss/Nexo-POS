"""Pantalla de catálogo: gestión de productos y categorías."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QAbstractItemView,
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
from ...domain.models import Product
from ...domain.money import format_money, to_cents
from ..design_system.components import PrimaryButton
from ..widgets.toast import Toast


class ProductDialog(QDialog):
    """Diálogo de ficha de producto."""

    def __init__(self, product: Product | None, parent=None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Ficha de producto" if product is None else "Editar producto")
        self._product = product
        form = QFormLayout(self)
        form.setSpacing(12)

        self.sku = QLineEdit(product.sku if product else "")
        self.barcode = QLineEdit(product.barcode if product and product.barcode else "")
        self.name = QLineEdit(product.name if product else "")
        self.category = QLineEdit(product.category if product and product.category else "General")
        self.cost = QLineEdit(str(product.cost_cents / 100) if product else "0")
        self.price = QLineEdit(str(product.price_cents / 100) if product else "0")
        self.stock = QSpinBox()
        self.stock.setRange(0, 999999)
        self.stock.setValue(product.stock if product else 0)
        self.min_stock = QSpinBox()
        self.min_stock.setRange(0, 999999)
        self.min_stock.setValue(product.min_stock if product else 0)
        self.unit = QLineEdit(product.unit if product else "Pza")

        for label, field in [
            ("SKU", self.sku),
            ("Código de barras", self.barcode),
            ("Nombre", self.name),
            ("Categoría", self.category),
            ("Costo (MXN)", self.cost),
            ("Precio (MXN)", self.price),
            ("Existencia", self.stock),
            ("Stock mínimo", self.min_stock),
            ("Unidad", self.unit),
        ]:
            form.addRow(label, field)

        btn = QPushButton("Guardar")
        btn.setObjectName("Primary")
        btn.clicked.connect(self.accept)
        form.addRow(btn)

    def product(self) -> Product:
        """Retorna el producto validado."""
        return Product(
            id=self._product.id if self._product else None,
            sku=self.sku.text().strip(),
            barcode=self.barcode.text().strip() or None,
            name=self.name.text().strip(),
            cost_cents=to_cents(self.cost.text() or "0"),
            price_cents=to_cents(self.price.text() or "0"),
            stock=self.stock.value(),
            min_stock=self.min_stock.value(),
            unit=self.unit.text().strip() or "Pza",
        )


class CatalogScreen(QWidget):
    """Pantalla de gestión del catálogo de productos."""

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
        self.filter.setPlaceholderText("Filtrar productos...")
        self.filter.textChanged.connect(self._refresh)
        bar.addWidget(self.filter, 1)

        add_btn = PrimaryButton("＋ Nuevo producto")
        add_btn.clicked.connect(self._new_product)
        bar.addWidget(add_btn)

        edit_btn = QPushButton("Editar")
        edit_btn.clicked.connect(self._edit_product)
        bar.addWidget(edit_btn)
        layout.addLayout(bar)

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(
            ["SKU", "Código", "Nombre", "Categoría", "Costo", "Precio", "Stock", "Mínimo", "Unidad"]
        )
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        layout.addWidget(self.table, 1)

        self.toast = Toast("")
        self.toast.hide()
        self._refresh()

    def _refresh(self) -> None:
        """Carga la tabla de productos filtrada."""
        term = self.filter.text().lower()
        products = self.container.catalog.list_products(search=term)
        self.table.setRowCount(len(products))
        for i, p in enumerate(products):
            values = [
                p.sku,
                p.barcode or "",
                p.name,
                p.category or "General",
                format_money(p.cost_cents),
                format_money(p.price_cents),
                str(p.stock),
                str(p.min_stock),
                p.unit,
            ]
            for j, v in enumerate(values):
                self.table.setItem(i, j, QTableWidgetItem(str(v)))

    def _new_product(self) -> None:
        dialog = ProductDialog(None, self)
        if dialog.exec():
            self.container.catalog.save_product(dialog.product())
            self._show_toast("Producto creado", "success")
            self._refresh()

    def _edit_product(self) -> None:
        row = self.table.currentRow()
        if row < 0:
            self._show_toast("Selecciona un producto", "warning")
            return
        sku = self.table.item(row, 0).text()
        product = next((p for p in self.container.catalog.list_products() if p.sku == sku), None)
        if not product:
            return
        dialog = ProductDialog(product, self)
        if dialog.exec():
            self.container.catalog.save_product(dialog.product())
            self._show_toast("Producto actualizado", "success")
            self._refresh()

    def _show_toast(self, message: str, kind: str = "info") -> None:
        self.toast._message = message
        self.toast._kind = kind
        self.toast.adjustSize()
        self.toast.move(self.width() - self.toast.width() - 16, 16)
        self.toast.show()
        self.toast.show_toast()
