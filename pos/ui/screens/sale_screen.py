"""Pantalla de venta: rejilla de productos, ticket, cobro y cambio."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from ...app.container import AppContainer
from ...domain.models import PaymentMethod, Product
from ...domain.money import format_money, to_cents
from ...services.cart import Cart
from ..design_system.components import PrimaryButton, Surface
from ..widgets.numeric_keypad import NumericKeypad
from ..widgets.product_grid import ProductGridView
from ..widgets.ticket_view import TicketView
from ..widgets.toast import Toast


class SaleScreen(QWidget):
    """Pantalla principal de cobro de la caja.

    Concatena: búsqueda instantánea, categorías, rejilla virtualizada,
    ticket lateral, formas de pago, cambio y botón de cobro.
    """

    def __init__(self, container: AppContainer, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.container = container
        self.cart = Cart()
        self._build_ui()

    def _build_ui(self) -> None:
        """Construye el layout completo de la pantalla."""
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(12)

        # Barra superior: búsqueda + categorías
        top = QHBoxLayout()
        top.setSpacing(12)
        self.search = QLineEdit()
        self.search.setPlaceholderText("Buscar nombre, SKU o código de barras...")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._on_search)
        top.addWidget(self.search, 2)

        self.category_combo = QComboBox()
        self.category_combo.addItem("Todas", None)
        self.category_combo.currentIndexChanged.connect(self._on_search)
        top.addWidget(self.category_combo, 1)

        self.hold_btn = QPushButton("Pausar")
        self.hold_btn.setObjectName("Ghost")
        self.hold_btn.clicked.connect(self._hold_sale)
        top.addWidget(self.hold_btn)

        self.clear_btn = QPushButton("Vaciar")
        self.clear_btn.setObjectName("Ghost")
        self.clear_btn.clicked.connect(self._clear_cart)
        top.addWidget(self.clear_btn)
        layout.addLayout(top)

        # Contenido: rejilla + ticket + cobro
        body = QHBoxLayout()
        body.setSpacing(12)

        # Rejilla de productos
        self.grid = ProductGridView(columns=4)
        self.grid.set_click_handlers(on_click=self._add_to_cart, on_double=self._add_and_focus)
        body.addWidget(self.grid, 3)

        # Panel derecho
        right = QVBoxLayout()
        right.setSpacing(12)

        self.ticket = TicketView()
        self.ticket.setMinimumHeight(320)
        self.ticket.setMaximumHeight(420)
        right.addWidget(self.ticket, 2)

        # Pago
        pay = Surface("Cobro")
        pay_layout = QVBoxLayout(pay)
        pay_layout.setContentsMargins(16, 12, 16, 12)
        pay_layout.setSpacing(12)

        row = QHBoxLayout()
        self.payment_combo = QComboBox()
        self.payment_combo.addItems(["Efectivo", "Tarjeta", "Transferencia", "Mixto"])
        row.addWidget(QLabel("Pago"))
        row.addWidget(self.payment_combo, 1)
        pay_layout.addLayout(row)

        self.received = QLineEdit()
        self.received.setPlaceholderText("Recibido")
        self.received.textChanged.connect(self._update_totals)
        pay_layout.addWidget(QLabel("Recibido"))
        pay_layout.addWidget(self.received)

        self.total_label = QLabel("TOTAL  MXN $0.00")
        self.total_label.setObjectName("Total")
        pay_layout.addWidget(self.total_label)

        self.change_label = QLabel("Cambio  MXN $0.00")
        self.change_label.setObjectName("Subtitle")
        pay_layout.addWidget(self.change_label)

        self.checkout_btn = PrimaryButton("COBRAR  (F10)")
        self.checkout_btn.clicked.connect(self._checkout)
        pay_layout.addWidget(self.checkout_btn)

        self.quick_cash = QPushButton("Cambio rápido: $50 / $100 / $200")
        self.quick_cash.setObjectName("Ghost")
        self.quick_cash.clicked.connect(self._quick_cash)
        pay_layout.addWidget(self.quick_cash)

        right.addWidget(pay)
        body.addLayout(right, 2)

        layout.addLayout(body, 1)

        # Teclado numérico
        self.keypad = NumericKeypad()
        self.keypad.set_callback(self._keypad_input)
        layout.addWidget(self.keypad)

        # Toast
        self.toast = Toast("")
        self.toast.hide()

        self._refresh_categories()
        self._refresh_catalog("")
        self._update_totals()

    def _refresh_categories(self) -> None:
        """Carga las categorías en el combo."""
        self.category_combo.blockSignals(True)
        self.category_combo.clear()
        self.category_combo.addItem("Todas", None)
        for cat in self.container.catalog.list_categories():
            self.category_combo.addItem(cat["name"], cat["id"])
        self.category_combo.blockSignals(False)

    def _refresh_catalog(self, term: str) -> None:
        """Actualiza la rejilla con la búsqueda y categoría actuales."""
        cat_id = self.category_combo.currentData()
        products = self.container.catalog.search_instant(term)
        if cat_id is not None:
            products = [p for p in products if p.category_id == cat_id]
        self.grid.set_products(products)

    def _on_search(self) -> None:
        """Actualiza la rejilla al cambiar búsqueda o categoría."""
        self._refresh_catalog(self.search.text())

    def _add_to_cart(self, product: Product) -> None:
        """Agrega un producto al carrito."""
        if product.stock <= 0:
            self._show_toast("Producto agotado", "error")
            return
        self.cart.add(product, 1)
        self._update_totals()

    def _add_and_focus(self, product: Product) -> None:
        """Agrega y actualiza (doble clic)."""
        self._add_to_cart(product)

    def _keypad_input(self, key: str) -> None:
        """Ingresa un valor al campo de recibido."""
        current = self.received.text()
        if key == "⌫":
            current = current[:-1]
        elif key == ".":
            if "." not in current:
                current = current + "."
        else:
            if key == "0" and not current:
                return
            current = current + key
        self.received.setText(current)

    def _quick_cash(self) -> None:
        """Pone un valor rápido de recibido según el total."""
        total = self.cart.total_cents()
        for amount in (5000, 10000, 20000):
            if amount >= total:
                self.received.setText(f"{amount / 100:.2f}")
                break
        else:
            # Si no hay valor rápido, usa redondeo al billete superior
            next_bill = ((total // 10000) + 1) * 10000
            self.received.setText(f"{next_bill / 100:.2f}")

    def _update_totals(self) -> None:
        """Actualiza totales y cambio."""
        total = self.cart.total_cents()
        self.total_label.setText(f"TOTAL  {format_money(total)}")
        self.ticket.set_cart(self.cart, rate_percent=16)
        self.ticket.update()

        method = self.payment_combo.currentText()
        if method in ("Efectivo", "Mixto") and self.received.text():
            try:
                received = to_cents(self.received.text())
                change = max(0, received - total)
                self.change_label.setText(f"Cambio  {format_money(change)}")
            except Exception:
                self.change_label.setText("Cambio  —")
        else:
            self.change_label.setText("Cambio  —")

    def _checkout(self) -> None:
        """Ejecuta el cobro del carrito."""
        if self.cart.is_empty():
            self._show_toast("Agrega productos antes de cobrar", "warning")
            return
        method_text = self.payment_combo.currentText()
        method = {
            "Efectivo": PaymentMethod.CASH,
            "Tarjeta": PaymentMethod.CARD,
            "Transferencia": PaymentMethod.TRANSFER,
            "Mixto": PaymentMethod.MIXED,
        }[method_text]

        received = 0
        if method in (PaymentMethod.CASH, PaymentMethod.MIXED):
            if not self.received.text():
                self._show_toast("Ingresa el efectivo recibido", "warning")
                return
            try:
                received = to_cents(self.received.text())
            except Exception:
                self._show_toast("Importe inválido", "error")
                return

        try:
            sale = self.container.sale.checkout(
                cart=self.cart,
                payment_method=method,
                received_cents=received,
                customer_id=None,
                rate_percent=16,
            )
            self._show_toast(
                f"Cobrado {format_money(sale.total_cents)} · Ticket {sale.ticket_number}",
                "success",
            )
            self._clear_cart()
            self._refresh_catalog(self.search.text())
        except Exception as exc:
            self._show_toast(str(exc), "error")

    def _hold_sale(self) -> None:
        """Pausa la venta actual en espera."""
        if self.cart.is_empty():
            self._show_toast("No hay productos para pausar", "warning")
            return
        hold_id = self.container.sale.hold(self.cart)
        self._show_toast(f"Venta en espera guardada (#{hold_id})", "info")
        self._clear_cart()

    def _clear_cart(self) -> None:
        """Vacía el carrito."""
        self.cart.clear()
        self.received.clear()
        self._update_totals()

    def _show_toast(self, message: str, kind: str = "info") -> None:
        """Muestra un toast."""
        self.toast._message = message
        self.toast._kind = kind
        self.toast.adjustSize()
        self.toast.move(self.width() - self.toast.width() - 16, 16)
        self.toast.show()
        self.toast.show_toast()

    def keyPressEvent(self, event) -> None:  # noqa: N802
        """Maneja teclas F10 (cobrar) y F9 (pausar)."""
        if event.key() == Qt.Key.Key_F10:
            self._checkout()
        elif event.key() == Qt.Key.Key_F9:
            self._hold_sale()
        else:
            super().keyPressEvent(event)
