"""Migraciones versionadas de base de datos.

Se aplican en orden con una tabla ``schema_version``. Una migración ya
publicada nunca se edita; si cambia el esquema se agrega una nueva.
"""

from __future__ import annotations

import sqlite3

#: Versiones disponibles, en orden creciente. Cada elemento es (versión, SQL).
MIGRATIONS: list[tuple[int, str]] = [
    (
        1,
        """
        -- Esquema inicial del POS: catálogo, ventas, inventario y caja.
        CREATE TABLE settings (
            key   TEXT PRIMARY KEY,
            value TEXT NOT NULL
        );

        CREATE TABLE categories (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            icon       TEXT,
            sort_order INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE UNIQUE INDEX ix_categories_name ON categories(name);

        CREATE TABLE products (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            sku        TEXT NOT NULL UNIQUE,
            barcode    TEXT UNIQUE,
            name       TEXT NOT NULL,
            category_id INTEGER REFERENCES categories(id),
            cost_cents INTEGER NOT NULL DEFAULT 0,
            price_cents INTEGER NOT NULL,
            stock      INTEGER NOT NULL DEFAULT 0,
            min_stock  INTEGER NOT NULL DEFAULT 0,
            unit       TEXT NOT NULL DEFAULT 'Pza',
            image_path TEXT,
            status     TEXT NOT NULL DEFAULT 'active',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        CREATE INDEX ix_products_category ON products(category_id);
        CREATE INDEX ix_products_barcode ON products(barcode);

        CREATE TABLE customers (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            phone      TEXT,
            email      TEXT,
            address    TEXT,
            notes      TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE suppliers (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            name       TEXT NOT NULL,
            phone      TEXT,
            email      TEXT,
            address    TEXT,
            notes      TEXT,
            created_at TEXT NOT NULL
        );

        CREATE TABLE sales (
            id              INTEGER PRIMARY KEY AUTOINCREMENT,
            ticket_number   TEXT NOT NULL UNIQUE,
            created_at      TEXT NOT NULL,
            customer_id     INTEGER REFERENCES customers(id),
            status          TEXT NOT NULL DEFAULT 'completed',
            subtotal_cents  INTEGER NOT NULL DEFAULT 0,
            discount_cents  INTEGER NOT NULL DEFAULT 0,
            tax_cents       INTEGER NOT NULL DEFAULT 0,
            total_cents     INTEGER NOT NULL,
            change_cents    INTEGER NOT NULL DEFAULT 0,
            payment_summary TEXT NOT NULL DEFAULT ''
        );
        CREATE INDEX ix_sales_created ON sales(created_at);

        CREATE TABLE sale_items (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id          INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
            product_id       INTEGER NOT NULL REFERENCES products(id),
            sku              TEXT NOT NULL,
            name             TEXT NOT NULL,
            quantity         INTEGER NOT NULL,
            unit_price_cents INTEGER NOT NULL,
            cost_cents       INTEGER NOT NULL DEFAULT 0,
            discount_cents   INTEGER NOT NULL DEFAULT 0,
            line_total_cents INTEGER NOT NULL
        );
        CREATE INDEX ix_sale_items_sale ON sale_items(sale_id);

        CREATE TABLE payments (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            sale_id      INTEGER NOT NULL REFERENCES sales(id) ON DELETE CASCADE,
            method       TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            reference    TEXT
        );
        CREATE INDEX ix_payments_sale ON payments(sale_id);

        CREATE TABLE stock_movements (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            product_id INTEGER NOT NULL REFERENCES products(id),
            kind       TEXT NOT NULL,
            quantity   INTEGER NOT NULL,
            reference  TEXT,
            notes      TEXT
        );
        CREATE INDEX ix_stock_movements_product ON stock_movements(product_id);

        CREATE TABLE cash_sessions (
            id               INTEGER PRIMARY KEY AUTOINCREMENT,
            opened_at        TEXT NOT NULL,
            closed_at        TEXT,
            opening_cents    INTEGER NOT NULL DEFAULT 0,
            counted_cents    INTEGER,
            expected_cents   INTEGER,
            difference_cents INTEGER,
            status           TEXT NOT NULL DEFAULT 'open'
        );

        CREATE TABLE cash_movements (
            id           INTEGER PRIMARY KEY AUTOINCREMENT,
            session_id   INTEGER NOT NULL REFERENCES cash_sessions(id) ON DELETE CASCADE,
            created_at   TEXT NOT NULL,
            kind         TEXT NOT NULL,
            amount_cents INTEGER NOT NULL,
            description  TEXT
        );
        CREATE INDEX ix_cash_movements_session ON cash_movements(session_id);

        CREATE TABLE audit_log (
            id         INTEGER PRIMARY KEY AUTOINCREMENT,
            created_at TEXT NOT NULL,
            action     TEXT NOT NULL,
            detail     TEXT
        );
        """,
    ),
    (
        2,
        """
        -- Historial de ventas en espera (pausadas y recuperables).
        CREATE TABLE held_sales (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            cart_payload  TEXT NOT NULL,
            total_cents   INTEGER NOT NULL,
            created_at    TEXT NOT NULL,
            updated_at    TEXT NOT NULL
        );
        """,
    ),
]


def apply_migrations(conn: sqlite3.Connection) -> list[int]:
    """Aplica las migraciones pendientes sobre la conexión.

    Args:
        conn: Conexión SQLite con ``PRAGMA foreign_keys=ON``.

    Retorna:
        Lista de versiones aplicadas en esta ejecución.
    """
    conn.execute(
        "CREATE TABLE IF NOT EXISTS schema_version (version INTEGER PRIMARY KEY, applied_at TEXT NOT NULL)"
    )
    applied = {row[0] for row in conn.execute("SELECT version FROM schema_version").fetchall()}
    done: list[int] = []
    for version, sql in MIGRATIONS:
        if version in applied:
            continue
        conn.executescript(sql)
        conn.execute(
            "INSERT INTO schema_version(version, applied_at) VALUES(?, datetime('now'))", (version,)
        )
        done.append(version)
    return done


def current_version(conn: sqlite3.Connection) -> int:
    """Retorna la versión de esquema actual."""
    if not conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name='schema_version'"
    ).fetchone():
        return 0
    row = conn.execute("SELECT MAX(version) FROM schema_version").fetchone()
    return int(row[0]) if row and row[0] is not None else 0
