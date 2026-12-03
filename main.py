"""Punto de entrada de Nexo POS.

Ejecuta la aplicación de escritorio. Para desarrollo:
    python main.py
"""

import sys


def main() -> int:
    """Lanza la aplicación."""
    from pos.app.application import run

    return run()


if __name__ == "__main__":
    sys.exit(main())
