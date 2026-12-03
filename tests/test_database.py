from app.database import Base, Product, Sale, SaleItem
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

def test_product_and_sale_persistence():
    engine=create_engine("sqlite://")
    Base.metadata.create_all(engine)
    Session=sessionmaker(bind=engine)
    with Session.begin() as session:
        product=Product(sku="T-001",name="Producto de prueba",category="General",price=25,stock=5)
        session.add(product)
        session.flush()
        sale=Sale(total=50,payment_method="Efectivo")
        sale.items.append(SaleItem(product_id=product.id,product_name=product.name,quantity=2,unit_price=25))
        product.stock-=2
        session.add(sale)
    with Session() as session:
        assert session.query(Product).one().stock==3
        assert session.query(Sale).one().total==50
        assert len(session.query(SaleItem).all())==1
