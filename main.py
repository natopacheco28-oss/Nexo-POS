"""Punto de entrada de Punto8 Sistema POS."""
import sys
from pathlib import Path
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication
from app.window import MainWindow
from app.database import initialize_database

def main() -> int:
    initialize_database()
    app = QApplication(sys.argv)
    app.setApplicationName("Punto8")
    app.setOrganizationName("Punto8")
    app.setWindowIcon(QIcon(str(Path(__file__).resolve().parent / "assets" / "punto8-logo.webp")))
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
