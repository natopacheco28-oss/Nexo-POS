"""Pruebas de la base de datos, migraciones y respaldos."""

from pos.data.database import Database
from pos.data.migrations import current_version


def test_schema_version_applied(tmp_path):
    db = Database(tmp_path / "test.db")
    applied = db.init_schema()
    assert 1 in applied
    with db.connect() as conn:
        assert current_version(conn) == 2


def test_wal_mode(tmp_path):
    db = Database(tmp_path / "test.db")
    with db.connect() as conn:
        mode = conn.execute("PRAGMA journal_mode").fetchone()[0]
        assert mode.lower() == "wal"


def test_foreign_keys_on(tmp_path):
    db = Database(tmp_path / "test.db")
    with db.connect() as conn:
        fk = conn.execute("PRAGMA foreign_keys").fetchone()[0]
        assert fk == 1


def test_backup_creates_file(tmp_path):
    db = Database(tmp_path / "test.db")
    db.init_schema()
    backup = db.backup()
    assert backup.exists()


def test_rotate_backups(tmp_path):
    db = Database(tmp_path / "test.db")
    db.init_schema()
    for _ in range(35):
        db.backup(max_backups=30)
    backups = list((tmp_path / "backups").glob("nexopos_*.db"))
    assert len(backups) <= 30


def test_seed_creates_products(container):
    products = container.catalog.list_products()
    assert len(products) > 0


def test_seed_creates_categories(container):
    cats = container.catalog.list_categories()
    assert len(cats) >= 3
