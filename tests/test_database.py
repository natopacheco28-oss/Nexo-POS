from app.database import Database
import pytest

def test_sale_updates_stock_and_change(tmp_path):
 db=Database(tmp_path/'test.db')
 with db.connect() as c:
  c.execute("INSERT INTO products(sku,name,cost,price,stock,created_at) VALUES('T1','Test',5,10,4,'2026-01-01')")
  pid=c.execute("SELECT id FROM products WHERE sku='T1'").fetchone()[0]
 r=db.checkout([{'id':pid,'name':'Test','price':10,'quantity':2}],'Efectivo',25)
 assert r['total']==20 and r['change']==5
 assert db.scalar('SELECT stock FROM products WHERE id=?',(pid,))==2

def test_sale_failure_is_atomic(tmp_path):
 db=Database(tmp_path/'test.db')
 with db.connect() as c:
  c.execute("INSERT INTO products(sku,name,cost,price,stock,created_at) VALUES('T2','Test',5,10,1,'2026-01-01')")
  pid=c.execute("SELECT id FROM products WHERE sku='T2'").fetchone()[0]
 with pytest.raises(ValueError):db.checkout([{'id':pid,'name':'Test','price':10,'quantity':2}],'Tarjeta',10)
 assert db.scalar('SELECT COUNT(*) FROM sales')==0
 assert db.scalar('SELECT stock FROM products WHERE id=?',(pid,))==1

def test_purchase_and_cash(tmp_path):
 db=Database(tmp_path/'test.db')
 with db.connect() as c:
  c.execute("INSERT INTO products(sku,name,cost,price,stock,created_at) VALUES('T3','Test',5,10,1,'2026-01-01')")
  pid=c.execute("SELECT id FROM products WHERE sku='T3'").fetchone()[0]
 db.purchase(None,'OC1',pid,5,6)
 assert db.scalar('SELECT stock FROM products WHERE id=?',(pid,))==6
 db.open_cash(100);db.cash_move('Entrada',50,'Cambio')
 expected,diff=db.close_cash(150)
 assert expected==150 and diff==0
