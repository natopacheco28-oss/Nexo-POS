"""Bootstrap de la aplicación: QApplication, fuentes, log y arranque."""

from __future__ import annotations

import logging
import logging.handlers
import sys
from logging.handlers import RotatingFileHandler
from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication

from ..data.database import logs_dir
from .container import AppContainer


def setup_logging() -> logging.Logger:
    """Configura un log rotativo para excepciones no controladas.

    Retorna:
        Logger raíz de la aplicación.
    """
    logger = logging.getLogger("nexopos")
    logger.setLevel(logging.INFO)
    logger.propagate = False
    if not logger.handlers:
        handler = RotatingFileHandler(
            logs_dir() / "nexopos.log", maxBytes=2_000_000, backupCount=5, encoding="utf-8"
        )
        fmt = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        handler.setFormatter(fmt)
        logger.addHandler(handler)
    return logger


def register_fonts(app: QApplication) -> None:
    """Registra la tipografía Inter si está incluida, con respaldo Segoe UI.

    Args:
        app: Aplicación Qt.
    """
    font_dir = Path(__file__).resolve().parents[2] / "assets" / "fonts"
    if font_dir.exists():
        for font_file in font_dir.glob("*.ttf"):
            QFontDatabase.addApplicationFont(str(font_file))
    # Fuente de respaldo
    app.setFont(QFont("Inter", 10))


def run() -> int:
    """Punto de entrada de la aplicación.

    Retorna:
        Código de salida.
    """
    logger = setup_logging()
    app = QApplication(sys.argv)
    app.setApplicationName("Nexo POS")
    app.setOrganizationName("Nexo POS")
    register_fonts(app)

    try:
        container = AppContainer()
        container.ensure_seed()
        container.startup_backup()
    except Exception as exc:
        logger.exception("Fallo al inicializar la base: %s", exc)
        from PySide6.QtWidgets import QMessageBox

        dialog = QMessageBox()
        dialog.setIcon(QMessageBox.Icon.Critical)
        dialog.setWindowTitle("Nexo POS")
        dialog.setText("No se pudo inicializar la base de datos.")
        dialog.setInformativeText(str(exc))
        dialog.exec()
        return 1

    from ..ui.screens.main_window import MainWindow

    window = MainWindow(container)
    window.show()
    logger.info("Aplicación iniciada")
    return app.exec()
