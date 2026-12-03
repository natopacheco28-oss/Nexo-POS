"""Servicio de venta: cobro atómico y ventas en espera."""

from __future__ import annotations

import json
from datetime import datetime

from ..data.database import Database
from ..data.repositories import DatabaseSession
from ..domain.models import Payment, PaymentMethod, Sale, SaleItem
from ..domain.money import MoneyError, compute_change
from .cart import Cart


class SaleError(Exception):
    """Error de operación de venta."""


class SaleService:
    """Orquesta el cobro: valida, descuenta stock y registra todo atómicamente."""

    def __init__(self, repo: DatabaseSession, db: Database) -> None:
        self.repo = repo
        self.db = db

    def _validate_stock(self, cart: Cart) -> None:
        """Valida que haya stock suficiente para todas las partidas."""
        for item in cart.items:
            product = self.repo.products.get(item.product.id)
            if not product or product.status.value != "active":
                raise SaleError(f"Producto no disponible: {item.product.name}")
            if product.stock < item.quantity:
                raise SaleError(
                    f"Stock insuficiente para {item.product.name} (disponible {product.stock})"
                )

    def checkout(
        self,
        cart: Cart,
        payment_method: PaymentMethod,
        received_cents: int,
        customer_id: int | None = None,
        rate_percent: int = 16,
    ) -> Sale:
        """Cobra el carrito en una transacción atómica.

        Se registran juntos el ticket, partidas, pagos, movimientos de
        inventario y bitácora; si algo falla, no se guarda nada.

        Args:
            cart: Carrito con partidas y descuentos.
            payment_method: Forma de pago principal.
            received_cents: Importe entregado por el cliente (centavos).
            customer_id: Cliente asociado, opcional.
            rate_percent: Tasa de IVA en porcentaje.

        Retorna:
            La venta registrada.

        Levanta:
            SaleError: Si hay stock insuficiente o pagos inválidos.
        """
        if cart.is_empty():
            raise SaleError("Agrega productos antes de cobrar")

        self._validate_stock(cart)

        total = cart.total_cents(rate_percent)
        if payment_method in (PaymentMethod.CASH, PaymentMethod.MIXED):
            # Valida que el efectivo cubre el total; el cambio se deriva del pago
            try:
                compute_change(received_cents, total)
            except MoneyError as exc:
                raise SaleError(str(exc)) from exc

        sale = Sale(
            ticket_number=self.repo.sales.next_ticket_number(),
            created_at=datetime.now(),
            customer_id=customer_id,
            status="completed",
            items=[
                SaleItem(
                    product_id=i.product.id,
                    sku=i.product.sku,
                    name=i.product.name,
                    quantity=i.quantity,
                    unit_price_cents=i.product.price_cents,
                    cost_cents=i.product.cost_cents,
                    discount_cents=i.discount_cents,
                )
                for i in cart.items
            ],
            payments=[
                Payment(
                    method=payment_method,
                    amount_cents=(
                        received_cents
                        if payment_method in (PaymentMethod.CASH, PaymentMethod.MIXED)
                        else total
                    ),
                    reference=None,
                )
            ],
        )
        sale._discount_cents = cart.global_discount_cents

        with self.db.connect() as conn:
            conn.execute("BEGIN IMMEDIATE")
            try:
                sale_id = self.repo.sales.create_sale(
                    sale,
                    discount_cents=cart.global_discount_cents,
                    payment_summary=payment_method.value,
                    conn=conn,
                )
                sale.id = sale_id

                session = self.repo.cash.current_session()
                if session and payment_method in (PaymentMethod.CASH, PaymentMethod.MIXED):
                    self.repo.cash.add_movement(
                        session.id or 0,
                        "Venta",
                        total,
                        sale.ticket_number,
                        conn=conn,
                    )

                for item in cart.items:
                    self.repo.products.adjust_stock(item.product.id, -item.quantity, conn=conn)
                    self.repo.inventory.add_movement(
                        item.product.id,
                        "sale",
                        -item.quantity,
                        reference=sale.ticket_number,
                        notes="Salida por venta",
                        conn=conn,
                    )

                conn.execute(
                    "INSERT INTO audit_log(created_at, action, detail) VALUES(?,?,?)",
                    (datetime.now().isoformat(timespec="seconds"), "venta", sale.ticket_number),
                )
                conn.commit()
            except Exception:
                conn.rollback()
                raise

        self.db.log("Venta", sale.ticket_number)
        return sale

    def hold(self, cart: Cart, rate_percent: int = 16) -> int:
        """Guarda el carrito como venta en espera y retorna el id.

        Args:
            cart: Carrito a pausar.
            rate_percent: Tasa de IVA, para calcular el total guardado.

        Retorna:
            Id de la venta en espera.
        """
        if cart.is_empty():
            raise SaleError("No hay productos para pausar")
        payload = {
            "items": [
                {
                    "product_id": i.product.id,
                    "quantity": i.quantity,
                    "discount_cents": i.discount_cents,
                }
                for i in cart.items
            ],
            "global_discount_cents": cart.global_discount_cents,
        }
        with self.db.connect() as conn:
            cur = conn.execute(
                "INSERT INTO held_sales(cart_payload,total_cents,created_at,updated_at) "
                "VALUES(?,?,?,?)",
                (
                    json.dumps(payload),
                    cart.total_cents(rate_percent),
                    datetime.now().isoformat(timespec="seconds"),
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            return int(cur.lastrowid)

    def resume_hold(self, hold_id: int) -> Cart:
        """Restaura un carrito en espera.

        Args:
            hold_id: Id de la venta en espera.

        Retorna:
            Carrito reconstruido.
        """
        rows = self.db.rows("SELECT * FROM held_sales WHERE id=?", (hold_id,))
        if not rows:
            raise SaleError("Venta en espera no encontrada")
        payload = json.loads(rows[0]["cart_payload"])
        cart = Cart()
        for entry in payload["items"]:
            product = self.repo.products.get(int(entry["product_id"]))
            if product:
                cart.add(product, entry["quantity"])
                cart.set_line_discount(product.id, entry["discount_cents"])
        cart.set_global_discount(payload.get("global_discount_cents", 0))
        return cart

    def release_hold(self, hold_id: int) -> None:
        """Elimina una venta en espera (cuando se vacía o se cobra)."""
        with self.db.connect() as conn:
            conn.execute("DELETE FROM held_sales WHERE id=?", (hold_id,))

    def list_holds(self) -> list[dict]:
        """Lista las ventas en espera."""
        return self.db.rows("SELECT * FROM held_sales ORDER BY id DESC")
