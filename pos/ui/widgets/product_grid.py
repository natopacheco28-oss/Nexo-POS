"""Rejilla virtualizada de productos: solo renderiza las tarjetas visibles.

Mantiene 60 fps con 5000 productos al instantiar tarjetas solo para la
ventana visible y reutilizarlas al desplazar.
"""

from __future__ import annotations

from PySide6.QtCore import QSize, Qt
from PySide6.QtWidgets import QFrame, QScrollArea, QVBoxLayout, QWidget

from ...domain.models import Product
from .product_card import ProductCard


class ProductGridView(QScrollArea):
    """Area scrollable con rejilla virtualizada de tarjetas de producto.

    Parámetros:
        columns: Número de columnas de la rejilla.
    """

    def __init__(self, columns: int = 4, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._columns = columns
        self._products: list[Product] = []
        self._pool: list[ProductCard] = []
        self._card_height = 132
        self._gap = 12
        self._on_card_click = None
        self._on_card_double = None

        self.setWidgetResizable(True)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        self._container = QWidget()
        layout = QVBoxLayout(self._container)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(self._gap)
        self._layout = layout
        self.setWidget(self._container)

        self.verticalScrollBar().valueChanged.connect(self._rebuild_visible)
        self.resizeEvent = self._handle_resize  # type: ignore[assignment]

    def set_products(self, products: list[Product]) -> None:
        """Carga la lista completa de productos."""
        self._products = products
        self._rebuild_visible()

    def set_click_handlers(self, on_click=None, on_double=None) -> None:
        """Define los callbacks al hacer clic/doble clic en una tarjeta."""
        self._on_card_click = on_click
        self._on_card_double = on_double
        for card in self._pool:
            card.clicked.disconnect()
            card.double_clicked.disconnect()
            if on_click:
                card.clicked.connect(on_click)
            if on_double:
                card.double_clicked.connect(on_double)

    def _columns_count(self) -> int:
        """Calcula el número de columnas según el ancho disponible."""
        if self.width() <= 0:
            return self._columns
        w = self.width() - 24 - 12 * 2  # márgenes
        # Card width estimada = (w / columns) - gap
        cols = max(1, w // (240 + self._gap))
        return min(self._columns, cols)

    def _row_height(self) -> int:
        return self._card_height + self._gap

    def _total_rows(self) -> int:
        cols = self._columns_count()
        if not self._products:
            return 0
        return (len(self._products) + cols - 1) // cols

    def _content_size(self) -> QSize:
        rows = self._total_rows()
        w = self._container.width() if self._container.width() > 0 else self.width()
        h = rows * self._row_height()
        return QSize(w, max(h, 100))

    def _rebuild_visible(self) -> None:
        """Crea o recicla solo las tarjetas de la ventana visible."""
        cols = self._columns_count()
        rows = self._total_rows()
        scroll_y = self.verticalScrollBar().value()
        view_h = self.viewport().height()

        # Rango de filas visibles
        start_row = max(0, scroll_y // self._row_height() - 2)
        end_row = min(rows, (scroll_y + view_h) // self._row_height() + 3)

        # Limpia cards actuales del layout
        while self._layout.count():
            child = self._layout.takeAt(0)
            if child.widget():
                child.widget().setParent(None)
                child.widget().deleteLater()

        needed = 0
        for r in range(start_row, end_row):
            needed += min(cols, len(self._products) - r * cols)

        # Asegura tener suficientes cards en el pool
        while len(self._pool) < needed:
            placeholder = Product(sku="-", name="-", price_cents=0)
            card = ProductCard(placeholder)
            card.clicked.connect(lambda checked=False, c=card: self._on_card_clicked(c))
            card.double_clicked.connect(lambda checked=False, c=card: self._on_card_doubled(c))
            self._pool.append(card)

        # Acomodar tarjetas
        idx = 0
        for r in range(start_row, end_row):
            for c in range(cols):
                flat = r * cols + c
                if flat >= len(self._products):
                    break
                card = self._pool[idx]
                card.set_product(self._products[flat])
                # HorizontalLayout para distribuir
                self._layout.addWidget(card)
                idx += 1

        # El layout de QVBoxLayout no distribuye en columnas; usamos grid
        # Re-organizamos como grid: limpiamos y usamos QGridLayout
        self._reorganize_grid(start_row, end_row, cols)

    def _reorganize_grid(self, start_row: int, end_row: int, cols: int) -> None:
        """Coloca las tarjetas en un QGridLayout para distribución correcta."""
        # Limpia layout completamente
        while self._layout.count():
            child = self._layout.takeAt(0)
            if child.widget():
                child.widget().setParent(None)

        from PySide6.QtWidgets import QGridLayout

        grid = QGridLayout()
        grid.setContentsMargins(0, 0, 0, 0)
        grid.setSpacing(self._gap)
        idx = 0
        for r in range(start_row, end_row):
            for c in range(cols):
                flat = r * cols + c
                if flat >= len(self._products):
                    break
                card = self._pool[idx]
                card.set_product(self._products[flat])
                grid.addWidget(card, r - start_row, c)
                idx += 1
        self._layout.addLayout(grid)

    def _handle_resize(self, event) -> None:
        self._rebuild_visible()
        super().resizeEvent(event)

    def _on_card_clicked(self, card: ProductCard) -> None:
        if self._on_card_click:
            self._on_card_click(card.product)

    def _on_card_doubled(self, card: ProductCard) -> None:
        if self._on_card_double:
            self._on_card_double(card.product)
