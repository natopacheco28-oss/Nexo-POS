"""Ventana principal: navegación lateral y agrupación de pantallas."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from ...app.container import AppContainer
from ..design_system.tokens import DARK_TOKENS, LIGHT_TOKENS
from .cash_screen import CashScreen
from .catalog_screen import CatalogScreen
from .inventory_screen import InventoryScreen
from .sale_screen import SaleScreen


class MainWindow(QWidget):
    """Ventana raíz con sidebar de navegación y stack de pantallas."""

    NAV_ITEMS = [
        ("Venta", "F10 cobrar · F9 pausar"),
        ("Catálogo", "Gestión de productos"),
        ("Inventario", "Movimientos y trazabilidad"),
        ("Caja", "Turnos y cortes"),
    ]

    def __init__(self, container: AppContainer) -> None:
        super().__init__()
        self.container = container
        self.setWindowTitle("Nexo POS — Punto de Venta")
        self.resize(1500, 940)
        self.setMinimumSize(1100, 720)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Sidebar
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(220)
        sb_layout = QVBoxLayout(sidebar)
        sb_layout.setContentsMargins(0, 20, 0, 20)
        sb_layout.setSpacing(4)

        brand = QLabel("Nexo POS")
        brand.setObjectName("Brand")
        sb_layout.addWidget(brand)
        sb_layout.addWidget(QLabel("Sistema de punto de venta"))
        sb_layout.addSpacing(24)

        self.nav_buttons: list[QPushButton] = []
        for index, (label, tooltip) in enumerate(self.NAV_ITEMS):
            btn = QPushButton(label)
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setToolTip(tooltip)
            btn.setStyleSheet(
                "QPushButton { text-align: left; padding: 14px 20px; background: transparent; "
                "border: none; color: #9CA3AF; font-weight: 500; }"
                "QPushButton:hover { background: rgba(255,255,255,0.06); color: #F1F5F9; }"
                "QPushButton:checked { background: #2563EB; color: white; border-radius: 8px; }"
            )
            btn.clicked.connect(lambda checked=False, i=index: self._show(i))
            self.nav_buttons.append(btn)
            sb_layout.addWidget(btn)

        sb_layout.addStretch()

        # Botón de tema
        self.theme_btn = QPushButton("Tema oscuro")
        self.theme_btn.setObjectName("Ghost")
        self.theme_btn.clicked.connect(self._toggle_theme)
        sb_layout.addWidget(self.theme_btn)

        layout.addWidget(sidebar)

        # Contenido
        self.stack = QStackedWidget()
        self.sale_screen = SaleScreen(container)
        self.catalog_screen = CatalogScreen(container)
        self.inventory_screen = InventoryScreen(container)
        self.cash_screen = CashScreen(container)

        self.stack.addWidget(self.sale_screen)
        self.stack.addWidget(self.catalog_screen)
        self.stack.addWidget(self.inventory_screen)
        self.stack.addWidget(self.cash_screen)
        layout.addWidget(self.stack, 1)

        self.nav_buttons[0].setChecked(True)
        self._apply_theme(LIGHT_TOKENS)

    def _show(self, index: int) -> None:
        """Cambia a la pantalla indicada."""
        self.stack.setCurrentIndex(index)

    def _toggle_theme(self) -> None:
        """Alterna entre tema claro y oscuro."""
        current = self.stack.currentIndex()
        if self.theme_btn.text() == "Tema oscuro":
            self._apply_theme(DARK_TOKENS)
            self.theme_btn.setText("Tema claro")
        else:
            self._apply_theme(LIGHT_TOKENS)
            self.theme_btn.setText("Tema oscuro")
        self.stack.setCurrentIndex(current)

    def _apply_theme(self, tokens) -> None:
        """Aplica el conjunto de tokens a todos los widgets."""
        from PySide6.QtWidgets import QApplication

        from ..design_system.theme import build_stylesheet

        app = QApplication.instance()
        if app:
            app.setStyleSheet(build_stylesheet(tokens))

        # Aplicar tokens a widgets painted
        for w in self.findChildren(QWidget):
            if hasattr(w, "set_tokens"):
                w.set_tokens(tokens)
