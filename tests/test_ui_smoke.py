"""Pruebas de UI (smoke) que validan el montaje de las pantallas.

Requieren un entorno Qt funcional (en CI usa windows-latest con
QT_QPA_PLATFORM=offscreen). Validan que las pantallas se constructan
sin errores y responden a la interacción mínima.
"""

import pytest

pytest.importorskip("PySide6")

from PySide6.QtWidgets import QApplication  # noqa: E402

from pos.app.container import AppContainer  # noqa: E402
from pos.ui.screens.cash_screen import CashScreen  # noqa: E402
from pos.ui.screens.catalog_screen import CatalogScreen  # noqa: E402
from pos.ui.screens.inventory_screen import InventoryScreen  # noqa: E402
from pos.ui.screens.sale_screen import SaleScreen  # noqa: E402


@pytest.fixture
def app(qtbot):
    """Aplicación Qt para los tests de UI."""
    application = QApplication.instance() or QApplication([])
    return application


@pytest.fixture
def ui_container(tmp_path):
    """Contenedor con base temporal para UI."""
    return AppContainer(tmp_path / "ui_test.db")


def test_sale_screen_mounts(app, qtbot, ui_container):
    screen = SaleScreen(ui_container)
    qtbot.addWidget(screen)
    assert screen.cart.is_empty()
    # La rejilla carga productos del seed
    assert screen.grid._products


def test_catalog_screen_mounts(app, qtbot, ui_container):
    screen = CatalogScreen(ui_container)
    qtbot.addWidget(screen)
    assert screen.table.rowCount() > 0


def test_inventory_screen_mounts(app, qtbot, ui_container):
    screen = InventoryScreen(ui_container)
    qtbot.addWidget(screen)
    assert screen.table is not None


def test_cash_screen_mounts(app, qtbot, ui_container):
    screen = CashScreen(ui_container)
    qtbot.addWidget(screen)
    assert screen.status_label is not None
