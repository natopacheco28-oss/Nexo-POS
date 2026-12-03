"""Repositorios: acceso explícito a SQLite.

Se usa SQL explícito (no ORM) para mantener control total sobre las
transacciones y el rendimiento en consultas de catálogo y reportes.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from ..domain.models import (
    CashMovement,
    CashSession,
    Customer,
    Payment,
    PaymentMethod,
    Product,
    Sale,
    SaleItem,
    Supplier,
)
from .database import Database


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


class ProductRepository:
    """Repositorio de productos y categorías."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def list_active(self, search: str = "", category_id: int | None = None) -> list[Product]:
        """Lista productos activados con filtro de búsqueda y categoría."""
        query = "SELECT * FROM products WHERE status='active'"
        args: list[Any] = []
        if search:
            like = f"%{search.lower()}%"
            query += " AND (lower(name) LIKE ? OR lower(sku) LIKE ? OR lower(COALESCE(barcode,'')) LIKE ?)"
            args.extend([like, like, like])
        if category_id is not None:
            query += " AND category_id=?"
            args.append(category_id)
        query += " ORDER BY name LIMIT 1000"
        return [Product.model_validate(row) for row in self.db.rows(query, args)]

    def get(self, product_id: int) -> Product | None:
        """Obtiene un producto por id."""
        rows = self.db.rows("SELECT * FROM products WHERE id=?", (product_id,))
        return Product.model_validate(rows[0]) if rows else None

    def find_by_barcode(self, barcode: str) -> Product | None:
        """Busca producto por código de barras."""
        rows = self.db.rows("SELECT * FROM products WHERE barcode=?", (barcode,))
        return Product.model_validate(rows[0]) if rows else None

    def list_low_stock(self) -> list[Product]:
        """Productos con existencia <= mínimo."""
        rows = self.db.rows(
            "SELECT * FROM products WHERE status='active' AND stock<=min_stock ORDER BY name"
        )
        return [Product.model_validate(r) for r in rows]

    def create(self, product: Product) -> int:
        """Insertar un producto y retorna su id."""
        now = _now()
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO products(sku,barcode,name,category_id,cost_cents,price_cents,"
                "stock,min_stock,unit,image_path,status,created_at,updated_at) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (
                    product.sku,
                    product.barcode,
                    product.name,
                    product.category_id,
                    product.cost_cents,
                    product.price_cents,
                    product.stock,
                    product.min_stock,
                    product.unit,
                    product.image_path,
                    product.status.value,
                    now,
                    now,
                ),
            )
            return int(cur.lastrowid)

    def update(self, product: Product) -> None:
        """Actualiza un producto existente."""
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE products SET sku=?,barcode=?,name=?,category_id=?,cost_cents=?,"
                "price_cents=?,stock=?,min_stock=?,unit=?,image_path=?,status=?,updated_at=? "
                "WHERE id=?",
                (
                    product.sku,
                    product.barcode,
                    product.name,
                    product.category_id,
                    product.cost_cents,
                    product.price_cents,
                    product.stock,
                    product.min_stock,
                    product.unit,
                    product.image_path,
                    product.status.value,
                    _now(),
                    product.id,
                ),
            )

    def adjust_stock(self, product_id: int, delta: int, conn: Any = None) -> int:
        """Ajusta el stock de un producto y retorna el nuevo valor.

        Args:
            product_id: Producto a ajustar.
            delta: Cantidad con signo.
            conn: Conexión externa opcional (para transacciones compuestas).

        Retorna:
            Nuevo stock.
        """
        if conn is not None:
            conn.execute(
                "UPDATE products SET stock=stock+?, updated_at=? WHERE id=?",
                (delta, _now(), product_id),
            )
            row = conn.execute("SELECT stock FROM products WHERE id=?", (product_id,)).fetchone()
            return int(row[0])
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE products SET stock=stock+?, updated_at=? WHERE id=?",
                (delta, _now(), product_id),
            )
            row = conn.execute("SELECT stock FROM products WHERE id=?", (product_id,)).fetchone()
            return int(row[0])


class CategoryRepository:
    """Repositorio de categorías."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def list_all(self) -> list[dict[str, Any]]:
        """Lista todas las categorías ordenadas."""
        return self.db.rows("SELECT * FROM categories ORDER BY sort_order, name")

    def create(self, name: str, icon: str | None = None, sort_order: int = 0) -> int:
        """Crea una categoría."""
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO categories(name, icon, sort_order, created_at) VALUES(?,?,?,?)",
                (name, icon, sort_order, _now()),
            )
            return int(cur.lastrowid)


class SaleRepository:
    """Repositorio de ventas, partidas y pagos."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def next_ticket_number(self) -> str:
        """Genera un número de ticket siguiente (fecha + secuencia)."""
        prefix = datetime.now().strftime("N%y%m%d")
        row = self.db.scalar("SELECT COUNT(*) FROM sales")
        seq = int(row or 0) + 1
        return f"{prefix}-{seq:05d}"

    def create_sale(
        self,
        sale: Sale,
        discount_cents: int,
        payment_summary: str,
        conn: Any = None,
    ) -> int:
        """Inserta el ticket, sus partidas y pagos de forma atómica.

        Args:
            sale: Modelo de venta con partidas y pagos.
            discount_cents: Descuento global del ticket.
            payment_summary: Descripción de la forma de pago.
            conn: Conexión externa opcional (para transacciones compuestas).

        Retorna:
            Id de la venta.
        """
        own = conn is None
        if own:
            conn = self.db.raw_connect()
        try:
            cur = conn.execute(
                "INSERT INTO sales(ticket_number,created_at,customer_id,status,subtotal_cents,"
                "discount_cents,tax_cents,total_cents,change_cents,payment_summary) "
                "VALUES(?,?,?,?,?,?,?,?,?,?)",
                (
                    sale.ticket_number,
                    sale.created_at.isoformat(timespec="seconds"),
                    sale.customer_id,
                    sale.status.value,
                    sale.subtotal_cents,
                    discount_cents,
                    sale.tax_cents,
                    sale.total_cents,
                    sale.change_cents,
                    payment_summary,
                ),
            )
            sale_id = int(cur.lastrowid)
            for item in sale.items:
                conn.execute(
                    "INSERT INTO sale_items(sale_id,product_id,sku,name,quantity,unit_price_cents,"
                    "cost_cents,discount_cents,line_total_cents) VALUES(?,?,?,?,?,?,?,?,?)",
                    (
                        sale_id,
                        item.product_id,
                        item.sku,
                        item.name,
                        item.quantity,
                        item.unit_price_cents,
                        item.cost_cents,
                        item.discount_cents,
                        item.line_total_cents,
                    ),
                )
            for payment in sale.payments:
                conn.execute(
                    "INSERT INTO payments(sale_id,method,amount_cents,reference) VALUES(?,?,?,?)",
                    (sale_id, payment.method.value, payment.amount_cents, payment.reference),
                )
            if own:
                conn.commit()
            return sale_id
        finally:
            if own:
                conn.close()

    def get(self, sale_id: int) -> Sale | None:
        """Obtiene una venta completa con partidas y pagos."""
        rows = self.db.rows("SELECT * FROM sales WHERE id=?", (sale_id,))
        if not rows:
            return None
        sale = Sale.model_validate(rows[0])
        sale._discount_cents = rows[0]["discount_cents"]
        items = self.db.rows("SELECT * FROM sale_items WHERE sale_id=?", (sale_id,))
        sale.items = [SaleItem.model_validate(r) for r in items]
        payments = self.db.rows("SELECT * FROM payments WHERE sale_id=?", (sale_id,))
        sale.payments = [
            Payment(
                id=p["id"],
                sale_id=p["sale_id"],
                method=PaymentMethod(p["method"]),
                amount_cents=p["amount_cents"],
                reference=p["reference"],
            )
            for p in payments
        ]
        return sale

    def list_recent(self, limit: int = 50) -> list[Sale]:
        """Ventas recientes (sin partidas) para listas y reportes."""
        rows = self.db.rows("SELECT * FROM sales ORDER BY id DESC LIMIT ?", (limit,))
        result = []
        for r in rows:
            sale = Sale.model_validate(r)
            sale._discount_cents = r["discount_cents"]
            result.append(sale)
        return result

    def daily_summary(self, day: str) -> dict[str, int]:
        """Resumen de ventas por día: totales y conteo."""
        row = self.db.rows(
            "SELECT COUNT(*) cnt, COALESCE(SUM(total_cents),0) total, "
            "COALESCE(SUM(subtotal_cents),0) subtotal FROM sales "
            "WHERE substr(created_at,1,10)=?",
            (day,),
        )[0]
        return {
            "count": int(row["cnt"]),
            "total": int(row["total"]),
            "subtotal": int(row["subtotal"]),
        }


class CashRepository:
    """Repositorio de turnos de caja."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def open_session(self, opening_cents: int) -> int:
        """Abre un turno de caja."""
        with self.db.connect() as conn:
            conn.execute(
                "UPDATE cash_sessions SET status='closed', closed_at=? WHERE status='open'",
                (_now(),),
            )
            cur = conn.execute(
                "INSERT INTO cash_sessions(opened_at,opening_cents,status) VALUES(?,?,'open')",
                (_now(), opening_cents),
            )
            return int(cur.lastrowid)

    def current_session(self) -> CashSession | None:
        """Turno de caja abierto, o None."""
        rows = self.db.rows(
            "SELECT * FROM cash_sessions WHERE status='open' ORDER BY id DESC LIMIT 1"
        )
        return CashSession.model_validate(rows[0]) if rows else None

    def add_movement(
        self, session_id: int, kind: str, amount_cents: int, description: str = "", conn: Any = None
    ) -> int:
        """Registra un movimiento de efectivo.

        Args:
            session_id: Turno de caja.
            kind: Tipo de movimiento.
            amount_cents: Importe en centavos.
            description: Descripción.
            conn: Conexión externa opcional (transacciones compuestas).

        Retorna:
            Id del movimiento.
        """
        own = conn is None
        if own:
            conn = self.db.raw_connect()
        try:
            cur = conn.execute(
                "INSERT INTO cash_movements(session_id,created_at,kind,amount_cents,description) "
                "VALUES(?,?,?,?,?)",
                (session_id, _now(), kind, amount_cents, description),
            )
            if own:
                conn.commit()
            return int(cur.lastrowid)
        finally:
            if own:
                conn.close()

    def movements(self, session_id: int) -> list[CashMovement]:
        """Movimientos de un turno."""
        rows = self.db.rows(
            "SELECT * FROM cash_movements WHERE session_id=? ORDER BY id DESC", (session_id,)
        )
        return [CashMovement.model_validate(r) for r in rows]

    def close_session(self, session_id: int, counted_cents: int) -> CashSession:
        """Cierra el turno con el efectivo contado y calcula la diferencia."""
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM cash_sessions WHERE id=?", (session_id,)).fetchone()
            if not row:
                raise ValueError("Turno no encontrado")
            expected = int(row["opening_cents"])
            for m in conn.execute(
                "SELECT kind, amount_cents FROM cash_movements WHERE session_id=?", (session_id,)
            ).fetchall():
                amount = int(m["amount_cents"])
                if m["kind"] in ("Venta", "Entrada"):
                    expected += amount
                else:
                    expected -= amount
            difference = counted_cents - expected
            conn.execute(
                "UPDATE cash_sessions SET closed_at=?, counted_cents=?, expected_cents=?, "
                "difference_cents=?, status='closed' WHERE id=?",
                (_now(), counted_cents, expected, difference, session_id),
            )
            return CashSession.model_validate(
                dict(row)
                | {
                    "closed_at": _now(),
                    "counted_cents": counted_cents,
                    "expected_cents": expected,
                    "difference_cents": difference,
                    "status": "closed",
                }
            )


class ContactRepository:
    """Repositorio genérico de clientes y proveedores."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def list(self, table: str) -> list[dict[str, Any]]:
        """Lista contactos de la tabla indicada."""
        if table not in ("customers", "suppliers"):
            raise ValueError("Tabla inválida")
        return self.db.rows(f"SELECT * FROM {table} ORDER BY name")

    def create(self, table: str, contact: Customer | Supplier) -> int:
        """Crea un contacto."""
        if table not in ("customers", "suppliers"):
            raise ValueError("Tabla inválida")
        with self.db.connect() as conn:
            cur = conn.execute(
                f"INSERT INTO {table}(name,phone,email,address,notes,created_at) VALUES(?,?,?,?,?,?)",
                (
                    contact.name,
                    contact.phone,
                    contact.email,
                    contact.address,
                    contact.notes,
                    _now(),
                ),
            )
            return int(cur.lastrowid)


class InventoryRepository:
    """Repositorio de movimientos de inventario."""

    def __init__(self, db: Database) -> None:
        self.db = db

    def add_movement(
        self,
        product_id: int,
        kind: str,
        quantity: int,
        reference: str = "",
        notes: str = "",
        conn: Any = None,
    ) -> int:
        """Registra un movimiento de inventario.

        Args:
            product_id: Producto.
            kind: Tipo de movimiento.
            quantity: Cantidad con signo.
            reference: Referencia.
            notes: Notas.
            conn: Conexión externa opcional (transacciones compuestas).

        Retorna:
            Id del movimiento.
        """
        own = conn is None
        if own:
            conn = self.db.raw_connect()
        try:
            cur = conn.execute(
                "INSERT INTO stock_movements(created_at,product_id,kind,quantity,reference,notes) "
                "VALUES(?,?,?,?,?,?)",
                (_now(), product_id, kind, quantity, reference, notes),
            )
            if own:
                conn.commit()
            return int(cur.lastrowid)
        finally:
            if own:
                conn.close()

    def list_movements(self, limit: int = 200) -> list[dict[str, Any]]:
        """Movimientos recientes con datos del producto."""
        return self.db.rows(
            "SELECT m.created_at, m.product_id, p.sku, p.name, m.kind, m.quantity, m.reference, m.notes "
            "FROM stock_movements m JOIN products p ON p.id=m.product_id "
            "ORDER BY m.id DESC LIMIT ?",
            (limit,),
        )


class DatabaseSession:
    """Facade que agrupa todos los repositorios."""

    def __init__(self, db: Database) -> None:
        self.db = db
        self.products = ProductRepository(db)
        self.categories = CategoryRepository(db)
        self.sales = SaleRepository(db)
        self.cash = CashRepository(db)
        self.contacts = ContactRepository(db)
        self.inventory = InventoryRepository(db)
