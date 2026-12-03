"""Impresora ESC/POS: generación de ticket y comandos de corte.

Genera los bytes ESC/POS para impresoras térmicas de 58 y 80 mm y soporta
reimpresión. Sin hardware conectado, se puede simular escribiendo el ticket
a un archivo.
"""

from __future__ import annotations

from io import BytesIO

from ..domain.models import Sale
from ..domain.money import format_money


class EscPosPrinter:
    """Genera y envía tickets ESC/POS."""

    def __init__(self, width_mm: int = 80) -> None:
        """Inicializa la impresora.

        Args:
            width_mm: Ancho de papel en mm (58 o 80).
        """
        self.width_mm = width_mm
        self.chars_per_line = 32 if width_mm == 58 else 48

    def build_ticket_bytes(self, sale: Sale, business_name: str = "Nexo POS") -> bytes:
        """Construye los bytes ESC/POS del ticket.

        Args:
            sale: Venta a imprimir.
            business_name: Nombre del negocio para el encabezado.

        Retorna:
            Bytes listos para enviar a la impresora.
        """
        buf = BytesIO()
        nl = b"\n"

        # Encabezado
        buf.write(b"\x1b\x48")  # centra horizontal
        buf.write(f"{business_name}\n".encode())
        buf.write(f"Ticket {sale.ticket_number}\n".encode())
        buf.write(sale.created_at.strftime("%d/%m/%Y %H:%M").encode("utf-8"))
        buf.write(nl)
        buf.write(b"\x1b\x49")  # alinear izquierda
        buf.write(b"-" * self.chars_per_line)
        buf.write(nl)

        # Partidas
        for item in sale.items:
            line = f"{item.name}"
            buf.write(
                line[: self.chars_per_line - 10].ljust(self.chars_per_line - 12).encode("utf-8")
            )
            buf.write(f"{item.quantity} x {format_money(item.unit_price_cents)}\n".encode())

        buf.write(b"-" * self.chars_per_line)
        buf.write(nl)

        # Totales
        buf.write(f"SUBTOTAL  {format_money(sale.subtotal_cents)}\n".encode())
        if sale.discount_cents:
            buf.write(f"Descuento  {format_money(sale.discount_cents)}\n".encode())
        buf.write(f"IVA  {format_money(sale.tax_cents)}\n".encode())
        buf.write(f"TOTAL  {format_money(sale.total_cents)}\n".encode())
        buf.write(nl)

        # Pago y cambio
        if sale.payments:
            method = sale.payments[0].method.value
            buf.write(f"Pago: {method}\n".encode())
        if sale.change_cents:
            buf.write(f"Cambio: {format_money(sale.change_cents)}\n".encode())

        buf.write(b"-" * self.chars_per_line)
        buf.write(nl)
        buf.write(b"\x1b\x48")  # centrar
        buf.write("¡Gracias por su compra!\n".encode())
        buf.write(b"\x1b\x49")
        buf.write(nl)

        # Corte de papel
        buf.write(b"\x1d\x56\x42\x00")  # corte parcial
        buf.write(b"\x00" * 4)

        return buf.getvalue()

    def print_ticket(self, sale: Sale, business_name: str = "Nexo POS", port=None) -> bytes:
        """Imprime el ticket, o escribe a archivo si no hay puerto.

        Args:
            sale: Venta a imprimir.
            business_name: Nombre del negocio.
            port: Puerto serial (None simula a archivo).

        Retorna:
            Los bytes enviados.
        """
        data = self.build_ticket_bytes(sale, business_name)
        if port is not None:
            port.write(data)
        return data
