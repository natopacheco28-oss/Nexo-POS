"""Lector de código de barras: captura por teclado o puerto serial.

Los lectores HID se presentan como teclados que envían el código y un
terminador. Esta clase normaliza la entrada y permite suscripción.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal


class BarcodeScanner(QObject):
    """Lector de código de barras con señal de código escaneado."""

    code_scanned = Signal(str)

    def handle_input(self, text: str) -> None:
        """Procesa una entrada del teclado/lector.

        Los lectores suelen enviar el código seguido de un retorno. Si el
        texto coincide con un patrón de código (longitud >= 4 y solo
        números), se emite como código escaneado.
        """
        cleaned = text.strip()
        if len(cleaned) >= 4 and cleaned.isdigit():
            self.code_scanned.emit(cleaned)
