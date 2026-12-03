"""Contenedor de inyección de dependencias y arranque de la aplicación."""

from __future__ import annotations

from pathlib import Path

from ..data.database import Database, data_dir, db_path
from ..data.repositories import DatabaseSession
from ..services.cash_service import CashService
from ..services.catalog_service import CatalogService
from ..services.inventory_service import InventoryService
from ..services.sale_service import SaleService


class AppContainer:
    """Agrupa todas las dependencias de la aplicación.

    La UI solo conoce este contenedor, nunca constructores directos,
    lo que mantiene la dirección de dependencias UI -> servicios -> repositorios.
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        """Inicializa la base, migraciones y servicios.

        Args:
            db_path: Ruta explícita para pruebas. Por defecto usa ``db_path()``.
        """
        self.db = Database(db_path)
        self.db.init_schema()
        self.repo = DatabaseSession(self.db)
        self.catalog = CatalogService(self.repo, self.db)
        self.sale = SaleService(self.repo, self.db)
        self.inventory = InventoryService(self.repo, self.db)
        self.cash = CashService(self.repo, self.db)

    def ensure_seed(self) -> None:
        """Carga datos de ejemplo si el catálogo está vacío."""
        self.db.seed()

    def startup_backup(self) -> Path | None:
        """Crea un respaldo al iniciar la app y retorna su ruta."""
        try:
            return self.db.backup()
        except Exception:
            return None

    @property
    def data_dir(self) -> Path:
        """Carpeta base de datos."""
        return data_dir()

    @property
    def database_path(self) -> Path:
        """Ruta de la base de datos."""
        return db_path()
