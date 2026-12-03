"""Modelos de dominio puro (sin Qt ni SQL).

Los modelos se validan con Pydantic y representan la realidad del negocio.
Los repositorios los transforman a filas de base de datos y los servicios
los usan para orquestar reglas.
"""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field, field_validator

from .money import normalize_cents


class Severity(str, Enum):
    """Nivel de alerta para estados de UI."""

    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    SUCCESS = "success"


class ProductStatus(str, Enum):
    """Estado comercial de un producto en el catálogo."""

    ACTIVE = "active"
    INACTIVE = "inactive"


class MovementKind(str, Enum):
    """Tipos de movimiento de inventario."""

    PURCHASE = "purchase"  # Entrada por compra
    ADJUSTMENT_IN = "adjustment_in"  # Ajuste al alza
    ADJUSTMENT_OUT = "adjustment_out"  # Ajuste a la baja (merma)
    SALE = "sale"  # Salida por venta
    OPENING = "opening"  # Existencia inicial


class PaymentMethod(str, Enum):
    """Formas de pago aceptadas en caja."""

    CASH = "cash"
    CARD = "card"
    TRANSFER = "transfer"
    MIXED = "mixed"
    CREDIT = "credit"


class SaleStatus(str, Enum):
    """Estado de un ticket de venta."""

    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"
    ON_HOLD = "on_hold"  # Venta en espera


class CashStatus(str, Enum):
    """Estado de un turno de caja."""

    OPEN = "open"
    CLOSED = "closed"


class Product(BaseModel):
    """Producto del catálogo con información de costo, precio e inventario."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    sku: str = Field(min_length=1, description="Código alfanumérico único")
    barcode: str | None = Field(default=None, description="Código de barras")
    name: str = Field(min_length=1, description="Nombre comercial")
    category_id: int | None = Field(default=None, description="Categoría")
    cost_cents: int = Field(ge=0, default=0, description="Costo en centavos")
    price_cents: int = Field(ge=0, description="Precio venta en centavos")
    stock: int = Field(default=0, ge=0, description="Existencia disponible")
    min_stock: int = Field(default=0, ge=0, description="Stock mínimo de alerta")
    unit: str = Field(default="Pza", description="Unidad de medida")
    image_path: str | None = Field(default=None, description="Imagen opcional")
    status: ProductStatus = ProductStatus.ACTIVE
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("sku", "name", mode="after")
    @classmethod
    def _strip_required(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("no puede estar vacío")
        return v

    @property
    def needs_restock(self) -> bool:
        """Indica si el producto está en o por debajo del stock mínimo."""
        return self.stock <= self.min_stock

    def margin_cents(self) -> int:
        """Margen bruto unitario en centavos."""
        return self.price_cents - self.cost_cents


class Category(BaseModel):
    """Categoría del catálogo para agrupar productos."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    name: str = Field(min_length=1)
    icon: str | None = Field(default=None, description="Icono o emoji")
    sort_order: int = Field(default=0, ge=0)

    @field_validator("name", mode="after")
    @classmethod
    def _strip_name(cls, v: str) -> str:
        v = v.strip()
        if not v:
            raise ValueError("no puede estar vacío")
        return v


class SaleItem(BaseModel):
    """Partida individual de un ticket de venta."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    sale_id: int | None = None
    product_id: int = Field(description="Producto origen")
    sku: str = Field(min_length=1)
    name: str = Field(min_length=1)
    quantity: int = Field(ge=1, description="Cantidad vendida")
    unit_price_cents: int = Field(ge=0, description="Precio unitario en venta")
    cost_cents: int = Field(ge=0, default=0, description="Costo unitario")
    discount_cents: int = Field(ge=0, default=0, description="Descuento por partida")

    @property
    def line_total_cents(self) -> int:
        """Total de la partida en centavos, sin descuentos globales."""
        return self.unit_price_cents * self.quantity

    @property
    def line_net_cents(self) -> int:
        """Total de la partida después del descuento de partida."""
        return max(0, self.line_total_cents - self.discount_cents)


class Payment(BaseModel):
    """Pago aplicado a un ticket (soporta pago mixto por componentes)."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    sale_id: int | None = None
    method: PaymentMethod = PaymentMethod.CASH
    amount_cents: int = Field(ge=0, description="Importe aplicado en centavos")
    reference: str | None = Field(default=None, description="Referencia tarjeta/transferencia")


class Sale(BaseModel):
    """Ticket de venta: partidas, totales, pagos y estado."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    ticket_number: str = Field(min_length=1, description="Número de ticket imprimible")
    created_at: datetime
    customer_id: int | None = None
    status: SaleStatus = SaleStatus.COMPLETED
    items: list[SaleItem] = Field(default_factory=list)
    payments: list[Payment] = Field(default_factory=list)

    @property
    def subtotal_cents(self) -> int:
        """Suma de las partidas antes de descuentos."""
        return sum(item.line_total_cents for item in self.items)

    @property
    def item_discounts_cents(self) -> int:
        """Suma de descuentos por partida."""
        return sum(item.discount_cents for item in self.items)

    @property
    def discount_cents(self) -> int:
        """Descuento global del ticket (capturado en la transacción)."""
        return getattr(self, "_discount_cents", 0)

    @discount_cents.setter
    def discount_cents(self, value: int) -> None:
        self._discount_cents = normalize_cents(value)

    @property
    def net_cents(self) -> int:
        """Subtotal menos descuentos por partida y globales."""
        return max(0, self.subtotal_cents - self.item_discounts_cents - self.discount_cents)

    @property
    def tax_cents(self) -> int:
        """IVA calculado sobre la base neta (por defecto 16% MX)."""
        tax = (self.net_cents * 16) // 100
        # Redondeo compensado para no rebasar la base neta
        return min(tax, self.net_cents)

    @property
    def total_cents(self) -> int:
        """Total a cobrar en centavos."""
        return self.net_cents + self.tax_cents

    @property
    def paid_cents(self) -> int:
        """Total ya pagado en centavos."""
        return sum(payment.amount_cents for payment in self.payments)

    @property
    def change_cents(self) -> int:
        """Cambio a devolver en centavos (si es mayor el pagado)."""
        return max(0, self.paid_cents - self.total_cents)

    @property
    def total_items(self) -> int:
        """Cantidad total de unidades vendidas en el ticket."""
        return sum(item.quantity for item in self.items)


class Customer(BaseModel):
    """Cliente del directorio (Fase 2 base, presente desde el inicio)."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    name: str = Field(min_length=1)
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    notes: str | None = None
    created_at: datetime | None = None


class Supplier(BaseModel):
    """Proveedor del directorio."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    name: str = Field(min_length=1)
    phone: str | None = None
    email: str | None = None
    address: str | None = None
    notes: str | None = None
    created_at: datetime | None = None


class StockMovement(BaseModel):
    """Registro de trazabilidad de inventario."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    created_at: datetime
    product_id: int
    kind: MovementKind
    quantity: int = Field(description="Cantidad con signo: positivo entrada, negativo salida")
    reference: str | None = Field(default=None, description="Referencia (ticket, orden, etc.)")
    notes: str | None = None


class CashMovement(BaseModel):
    """Movimiento de efectivo dentro de un turno de caja."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    session_id: int
    created_at: datetime
    kind: str = Field(description="Venta, Entrada, Retiro, etc.")
    amount_cents: int = Field(ge=0)
    description: str | None = None


class CashSession(BaseModel):
    """Turno de caja con apertura, arqueo y corte."""

    model_config = ConfigDict(from_attributes=True)

    id: int | None = None
    opened_at: datetime
    closed_at: datetime | None = None
    opening_cents: int = Field(ge=0, description="Fondo inicial en centavos")
    counted_cents: int | None = Field(default=None, ge=0, description="Efectivo contado al cierre")
    expected_cents: int | None = Field(default=None, ge=0, description="Esperado por operación")
    difference_cents: int | None = Field(default=None, description="Diferencia contada vs esperada")
    status: CashStatus = CashStatus.OPEN

    @property
    def is_open(self) -> bool:
        return self.status is CashStatus.OPEN
