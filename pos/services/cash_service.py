"""Servicio de caja: turnos, entradas, retiros y corte X/Z."""

from __future__ import annotations

from datetime import datetime

from ..data.database import Database
from ..data.repositories import DatabaseSession
from ..domain.models import CashSession
from ..domain.money import normalize_cents, to_cents


class CashError(Exception):
    """Error de operación de caja."""


class CashService:
    """Gestiona turnos de caja y cortes."""

    def __init__(self, repo: DatabaseSession, db: Database) -> None:
        self.repo = repo
        self.db = db

    def open(self, opening_cents: int) -> CashSession:
        """Abre un nuevo turno de caja.

        Args:
            opening_cents: Fondo inicial en centavos.

        Returns:
            Turno abierto.

        Raises:
            CashError: Si ya hay un turno abierto.
        """
        if self.repo.cash.current_session():
            raise CashError("Ya hay una caja abierta. Cierra el turno actual primero.")
        session_id = self.repo.cash.open_session(normalize_cents(opening_cents))
        self.db.log("Caja abierta", f"Fondo {opening_cents}")
        return CashSession(
            id=session_id,
            opened_at=datetime.now(),
            opening_cents=normalize_cents(opening_cents),
            status="open",
        )

    def current(self) -> CashSession | None:
        """Turno de caja abierto actual."""
        return self.repo.cash.current_session()

    def add_entry(self, amount_cents: int, description: str = "") -> None:
        """Registra una entrada de efectivo."""
        session = self._require_session()
        self.repo.cash.add_movement(
            session.id or 0, "Entrada", normalize_cents(amount_cents), description
        )

    def add_withdrawal(self, amount_cents: int, description: str = "") -> None:
        """Registra un retiro de efectivo."""
        session = self._require_session()
        self.repo.cash.add_movement(
            session.id or 0, "Retiro", normalize_cents(amount_cents), description
        )

    def _require_session(self) -> CashSession:
        session = self.repo.cash.current_session()
        if not session:
            raise CashError("Primero abre una caja")
        return session

    def expected_cents(self) -> int:
        """Calcula el efectivo esperado según el movimiento registrado."""
        session = self._require_session()
        expected = session.opening_cents or 0
        for movement in self.repo.cash.movements(session.id or 0):
            amount = movement.amount_cents
            if movement.kind in ("Venta", "Entrada"):
                expected += amount
            else:
                expected -= amount
        return max(0, expected)

    def close(self, counted_cents: int, make_backup: bool = True) -> CashSession:
        """Cierra el turno con corte Z (conteo final) y diferencia.

        Args:
            counted_cents: Efectivo contado al cierre.
            make_backup: Si True, crea un respaldo de la base al cerrar.

        Returns:
            Turno cerrado con diferencia.

        Raises:
            CashError: Si no hay turno abierto.
        """
        session = self._require_session()
        session_id = session.id
        counted = normalize_cents(counted_cents)
        closed = self.repo.cash.close_session(session_id, counted)
        if make_backup:
            self.db.backup()
        self.db.log(
            "Caja cerrada", f"Esperado {closed.expected_cents} diferencia {closed.difference_cents}"
        )
        return closed

    def cut_x(self) -> dict:
        """Corte X: informe intermedio sin cerrar el turno.

        Returns:
            Dict con esperado, movimientos y facturación del turno.
        """
        session = self._require_session()
        movements = self.repo.cash.movements(session.id or 0)
        expected = session.opening_cents or 0
        sales_total = 0
        for m in movements:
            if m.kind in ("Venta", "Entrada"):
                expected += m.amount_cents
                if m.kind == "Venta":
                    sales_total += m.amount_cents
            else:
                expected -= m.amount_cents
        return {
            "session_id": session.id,
            "opened_at": session.opened_at,
            "expected_cents": max(0, expected),
            "sales_total_cents": sales_total,
            "movement_count": len(movements),
        }

    def to_cents_from_input(self, value: str | int | float) -> int:
        """Convierte un valor de entrada a centavos."""
        return to_cents(value)
