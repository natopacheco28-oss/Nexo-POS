"""Persistencia local SQLite para Punto8 Sistema POS."""
from pathlib import Path
import os
from sqlalchemy import create_engine, String, Integer, Numeric, ForeignKey, DateTime, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, sessionmaker, relationship

def data_directory() -> Path:
    root = Path(os.environ.get("LOCALAPPDATA", Path.home() / ".local" / "share"))
    path = root / "Punto8"
    path.mkdir(parents=True, exist_ok=True)
    return path

DATABASE_PATH = data_directory() / "punto8.db"
engine = create_engine(f"sqlite:///{DATABASE_PATH.as_posix()}", connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(bind=engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass

class Product(Base):
    __tablename__ = "products"
    id: Mapped[int] = mapped_column(primary_key=True)
    sku: Mapped[str] = mapped_column(String(60), unique=True, index=True)
    name: Mapped[str] = mapped_column(String(160), index=True)
    category: Mapped[str] = mapped_column(String(80), default="General")
    price: Mapped[float] = mapped_column(Numeric(12, 2))
    stock: Mapped[int] = mapped_column(Integer, default=0)

class Sale(Base):
    __tablename__ = "sales"
    id: Mapped[int] = mapped_column(primary_key=True)
    created_at: Mapped[object] = mapped_column(DateTime, server_default=func.now())
    total: Mapped[float] = mapped_column(Numeric(12, 2))
    payment_method: Mapped[str] = mapped_column(String(30))
    items: Mapped[list["SaleItem"]] = relationship(cascade="all, delete-orphan")

class SaleItem(Base):
    __tablename__ = "sale_items"
    id: Mapped[int] = mapped_column(primary_key=True)
    sale_id: Mapped[int] = mapped_column(ForeignKey("sales.id"))
    product_id: Mapped[int] = mapped_column(ForeignKey("products.id"))
    product_name: Mapped[str] = mapped_column(String(160))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Numeric(12, 2))

def initialize_database() -> None:
    Base.metadata.create_all(engine)
    with SessionLocal() as session:
        if session.query(Product).count() == 0:
            session.add_all([
                Product(sku="BEB-001", name="Agua natural 1 L", category="Bebidas", price=14, stock=30),
                Product(sku="BEB-002", name="Refresco 600 ml", category="Bebidas", price=18, stock=24),
                Product(sku="ABR-001", name="Galletas", category="Abarrotes", price=16, stock=20),
                Product(sku="LIM-001", name="Detergente 850 g", category="Limpieza", price=39, stock=12),
            ])
            session.commit()
