"""Módulo central de manejo monetario.

Toda cantidad de dinero en el sistema se representa como **centavos enteros**
(entero ``int``), nunca como ``float``. El redondeo y la conversión a/desde
decimales se centralizan aquí para que no existan múltiples implementaciones.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

#: Cuanto vale una unidad monetaria (un peso mexicano) en centavos.
CENTS_PER_UNIT = 100

#: Motivo por defecto cuando se genera un redondeo.
ROUND_MODE = ROUND_HALF_UP


class MoneyError(ValueError):
    """Error de validación de un valor monetario."""


def to_cents(value: int | float | str | Decimal) -> int:
    """Convierte un valor decimal a centavos enteros.

    Parámetros:
        value: Valor decimal (pesos), ya sea ``int``, ``float``, ``str`` o ``Decimal``.

    Retorna:
        Entero con la cantidad de centavos, redondeado con *half up*.

    Levanta:
        MoneyError: Si el valor no es convertible o es negativo.
    """
    try:
        dec = Decimal(str(value))
    except Exception as exc:  # pragma: no cover - defensive
        raise MoneyError(f"Valor monetario inválido: {value!r}") from exc
    cents = (dec * CENTS_PER_UNIT).quantize(Decimal("1"), rounding=ROUND_MODE)
    if cents < 0:
        raise MoneyError("Los valores monetarios no pueden ser negativos")
    return int(cents)


def from_cents(cents: int) -> Decimal:
    """Convierte centavos enteros a decimal (pesos) con dos cifras.

    Retorna:
        ``Decimal`` con exactamente dos decimales (ej. 1234 -> Decimal("12.34")).
    """
    return (Decimal(int(cents)) / CENTS_PER_UNIT).quantize(Decimal("0.01"))


def format_money(cents: int, symbol: str = "MXN $") -> str:
    """Formatea centavos como texto para UI, con cifras separadas por miles.

    Parámetros:
        cents: Cantidad en centavos.
        symbol: Prefijo de moneda, por ejemplo ``"MXN $"``.

    Retorna:
        Texto tipo ``"MXN $1,234.56"``.
    """
    dec = from_cents(cents)
    grouped = f"{dec:,.2f}"
    return f"{symbol}{grouped}"


def normalize_cents(cents: int) -> int:
    """Normaliza un valor ya en centavos; útil para normalizar entradas de UI.

    Retorna:
        El mismo valor en centavos, validado como no negativo.
    """
    if not isinstance(cents, int):
        raise MoneyError("Los centavos deben ser un entero")
    if cents < 0:
        raise MoneyError("Los centavos no pueden ser negativos")
    return cents


def subtract(a: int, b: int) -> int:
    """Resta dos cantidades en centavos sin permitir resultados negativos."""
    result = normalize_cents(a) - normalize_cents(b)
    if result < 0:
        raise MoneyError("La resta generaría un valor negativo")
    return result


def compute_change(received: int, total: int) -> int:
    """Calcula el cambio (``recibido - total``) en centavos.

    Levanta:
        MoneyError: Si el importe recibido no cubre el total.
    """
    received = normalize_cents(received)
    total = normalize_cents(total)
    if received < total:
        raise MoneyError("El efectivo recibido no cubre el total")
    return received - total
