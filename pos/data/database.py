"""Conexión SQLite, configuración de rutas y utilidades de respaldo.

La base de datos vive fuera de la carpeta de instalación: en ``%APPDATA%``
por default, o junto al ``.exe`` si se activa el modo portable. Los respaldos
rotan a los últimos 30.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import sqlite3
import sys
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import Any

#: Directorio por defecto para datos en Windows (o XDG en Linux/macOS).
_APP_NAME = "NexoPOS"


def _local_data_dir() -> Path:
    """Retorna la carpeta de datos local del sistema."""
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / _APP_NAME
    base = os.environ.get("XDG_DATA_HOME") or str(Path.home() / ".local" / "share")
    return Path(base) / _APP_NAME


def is_portable() -> bool:
    """Indica si el modo portable está activado (archivo ``portable.flag`` junto al exe)."""
    exe_dir = Path(sys_executable_dir())
    return (exe_dir / "portable.flag").exists()


def sys_executable_dir() -> str:
    """Retorna el directorio del ejecutable actual o del intérprete."""
    if getattr(os, "frozen", False):
        return str(Path(sys.executable).parent)
    return str(Path(__file__).resolve().parents[3])


def data_dir() -> Path:
    """Retorna la carpeta base de datos, creando si es necesario."""
    base = Path(sys_executable_dir()) if is_portable() else _local_data_dir()
    base.mkdir(parents=True, exist_ok=True)
    return base


def db_path() -> Path:
    """Ruta de la base de datos principal."""
    return data_dir() / "nexopos.db"


def backups_dir() -> Path:
    """Carpeta donde se guardan los respaldos rotados."""
    path = data_dir() / "backups"
    path.mkdir(parents=True, exist_ok=True)
    return path


def logs_dir() -> Path:
    """Carpeta de logs rotativos."""
    path = data_dir() / "logs"
    path.mkdir(parents=True, exist_ok=True)
    return path


class Database:
    """Administra la conexión SQLite en modo WAL y el ciclo de vida de la base."""

    def __init__(self, path: str | Path | None = None) -> None:
        """Inicializa la base, aplica migraciones y crea el esquema.

        Args:
            path: Ruta explícita para pruebas. Si es None usa ``db_path()``.
        """
        self.path = Path(path) if path else db_path()
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as conn:
            conn.execute("PRAGMA journal_mode=WAL")
            conn.execute("PRAGMA foreign_keys=ON")
            conn.execute("PRAGMA synchronous=NORMAL")
            conn.execute("PRAGMA busy_timeout=20000")

    @contextmanager
    def connect(self):
        """Context manager que abre una conexión con pragmas y commit/rollback."""
        conn = sqlite3.connect(str(self.path), timeout=20)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=20000")
        try:
            yield conn
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            conn.close()

    def raw_connect(self) -> sqlite3.Connection:
        """Abre una conexión sin contexto, para transacciones compuestas."""
        conn = sqlite3.connect(str(self.path), timeout=20)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA foreign_keys=ON")
        conn.execute("PRAGMA busy_timeout=20000")
        return conn

    def init_schema(self) -> list[int]:
        """Aplica migraciones y configura valores por defecto."""
        from .migrations import apply_migrations

        applied: list[int] = []
        with self.connect() as conn:
            applied = apply_migrations(conn)
            conn.execute(
                "INSERT INTO settings(key, value) VALUES('business_name', 'Nexo POS') "
                "ON CONFLICT(key) DO NOTHING"
            )
            conn.execute(
                "INSERT INTO settings(key, value) VALUES('tax_rate', '16') "
                "ON CONFLICT(key) DO NOTHING"
            )
        return applied

    def _backups_dir(self) -> Path:
        """Carpeta de respaldos asociada a esta base."""
        path = self.path.parent / "backups"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def backup(self, max_backups: int = 30) -> Path:
        """Crea un respaldo y rota la carpeta a ``max_backups``.

        Retorna:
            Ruta del respaldo creado.
        """
        dest = self._backups_dir() / f"nexopos_{datetime.now().strftime('%Y%m%d_%H%M%S')}.db"
        src = sqlite3.connect(str(self.path))
        try:
            out = sqlite3.connect(str(dest))
            try:
                src.backup(out)
            finally:
                out.close()
        finally:
            src.close()
        self.rotate_backups(max_backups)
        return dest

    def rotate_backups(self, max_backups: int = 30) -> None:
        """Elimina los respaldos más antiguos, manteniendo los últimos ``max_backups``."""
        files = sorted(self._backups_dir().glob("nexopos_*.db"))
        for old in files[:-max_backups]:
            with contextlib.suppress(OSError):
                old.unlink()

    def export_to(self, dest: str | Path) -> Path:
        """Copia la base a una ruta elegida (respaldo portable)."""
        dest_path = Path(dest)
        dest_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(self.path, dest_path)
        return dest_path

    def log(self, action: str, detail: str = "") -> None:
        """Registra una acción en la bitácora de auditoría."""
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO audit_log(created_at, action, detail) VALUES(?, ?, ?)",
                (datetime.now().isoformat(timespec="seconds"), action, detail),
            )

    def rows(self, query: str, args: tuple | list = ()) -> list[dict[str, Any]]:
        """Ejecuta una consulta y retorna filas como diccionarios."""
        with self.connect() as conn:
            result = conn.execute(query, args).fetchall()
            return [dict(row) for row in result]

    def scalar(self, query: str, args: tuple | list = ()) -> Any:
        """Ejecuta una consulta y retorna el primer valor de la primera fila."""
        with self.connect() as conn:
            row = conn.execute(query, args).fetchone()
            return row[0] if row else None

    def set_setting(self, key: str, value: str) -> None:
        """Guarda o actualiza un valor de configuración."""
        with self.connect() as conn:
            conn.execute(
                "INSERT INTO settings(key, value) VALUES(?, ?) "
                "ON CONFLICT(key) DO UPDATE SET value=excluded.value",
                (key, value),
            )

    def get_setting(self, key: str, default: str = "") -> str:
        """Obtiene un valor de configuración."""
        row = self.scalar("SELECT value FROM settings WHERE key=?", (key,))
        return row if row is not None else default

    def seed(self) -> None:
        """Carga datos de ejemplo si el catálogo está vacío."""
        if self.scalar("SELECT COUNT(*) FROM products"):
            return
        with self.connect() as conn:
            cur = conn.execute(
                "INSERT INTO categories(name, icon, sort_order, created_at) VALUES(?,?,?,?)",
                ("Bebidas", "🥤", 1, datetime.now().isoformat(timespec="seconds")),
            )
            bebidas = int(cur.lastrowid)
            conn.execute(
                "INSERT INTO categories(name, icon, sort_order, created_at) VALUES(?,?,?,?)",
                ("Abarrotes", "🥫", 2, datetime.now().isoformat(timespec="seconds")),
            )
            abarrotes = int(cur.lastrowid)
            conn.execute(
                "INSERT INTO categories(name, icon, sort_order, created_at) VALUES(?,?,?,?)",
                ("Limpieza", "🧴", 3, datetime.now().isoformat(timespec="seconds")),
            )
            limpieza = int(cur.lastrowid)
            products = [
                ("AGU-001", "7501000000011", "Agua natural 1 L", bebidas, 800, 1400, 40, 6, "Pza"),
                ("REF-002", "7501000000028", "Refresco 600 ml", bebidas, 1100, 1800, 30, 6, "Pza"),
                ("AGU-003", "7501000000035", "Agua sabor 1 L", bebidas, 900, 1500, 24, 5, "Pza"),
                (
                    "GAL-004",
                    "7501000000042",
                    "Galletas paquete",
                    abarrotes,
                    900,
                    1600,
                    25,
                    5,
                    "Pza",
                ),
                (
                    "SAR-005",
                    "7501000000059",
                    "Sardinas enlatadas",
                    abarrotes,
                    1400,
                    2200,
                    18,
                    4,
                    "Pza",
                ),
                (
                    "DET-006",
                    "7501000000066",
                    "Detergente 850 g",
                    limpieza,
                    2500,
                    3900,
                    15,
                    4,
                    "Pza",
                ),
                ("JAB-007", "7501000000073", "Jabón para ropa", limpieza, 1800, 2900, 20, 5, "Pza"),
                (
                    "CAF-008",
                    "7501000000080",
                    "Café molido 250 g",
                    bebidas,
                    2200,
                    3500,
                    12,
                    4,
                    "Pza",
                ),
            ]
            now = datetime.now().isoformat(timespec="seconds")
            for sku, barcode, name, cat, cost, price, stock, min_stock, unit in products:
                conn.execute(
                    "INSERT INTO products(sku,barcode,name,category_id,cost_cents,price_cents,stock,"
                    "min_stock,unit,status,created_at,updated_at) VALUES(?,?,?,?,?,?,?,?,?,?,?,?)",
                    (
                        sku,
                        barcode,
                        name,
                        cat,
                        cost,
                        price,
                        stock,
                        min_stock,
                        unit,
                        "active",
                        now,
                        now,
                    ),
                )
                conn.execute(
                    "INSERT INTO stock_movements(created_at,product_id,kind,quantity,reference,notes) "
                    "VALUES(?,?,?,?,?,?)",
                    (
                        now,
                        conn.execute("SELECT last_insert_rowid()").fetchone()[0],
                        "opening",
                        stock,
                        "Seed",
                        "Existencias iniciales",
                    ),
                )
