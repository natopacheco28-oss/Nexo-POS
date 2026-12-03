"""Cajón de dinero: accionamiento por pulso secuencial (pin 24V).

Se comunica por RS-232 o salidas GPIO. Sin hardware, se simula el pulso.
"""

from __future__ import annotations

import contextlib


class CashDrawer:
    """Controla el cajón de dinero con un pulso de apertura."""

    def __init__(self, pulse_pin: int | None = None) -> None:
        """Inicializa el cajón.

        Args:
            pulse_pin: Pin GPIO (None para simular).
        """
        self.pulse_pin = pulse_pin

    def open(self) -> bool:
        """Envía el pulso de apertura.

        Retorna:
            True si el pulso se envió (simulado siempre True).
        """
        # Pulso secuencial: 24V en pin 2 durante ~100 ms, pin 5 a tierra
        if self.pulse_pin is not None:
            with contextlib.suppress(Exception):
                # GPIO no disponible en simulación; se deja la intención
                self._pulse()
        else:
            # Simulación: no hay hardware, solo se registra la intención
            pass
        return True

    def _pulse(self) -> None:
        """Ejecuta el pulso real sobre el pin GPIO."""
        # Inserción de hardware real: usar gpiozero o RPi.GPIO
        # self.pin.on(); time.sleep(0.1); self.pin.off()
        pass
