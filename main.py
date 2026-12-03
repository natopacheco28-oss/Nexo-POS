"""Punto de entrada de NEXO POS."""
import sys
from PySide6.QtWidgets import QApplication
from app.window import MainWindow
from app.database import initialize_database

def main() -> int:
    initialize_database()
    app = QApplication(sys.argv)
    app.setApplicationName("NEXO POS")
    app.setOrganizationName("NEXO")
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    return app.exec()

if __name__ == "__main__":
    raise SystemExit(main())
