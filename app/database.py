from pathlib import Path
from contextlib import contextmanager
from datetime import datetime
import os, sqlite3

def now(): return datetime.now().astimezone().isoformat(timespec="seconds")
def data_dir():
    p=Path(os.environ.get("LOCALAPPDATA",Path.home()/".local"/"share"))/"Punto8"
    p.mkdir(parents=True,exist_ok=True); return p
DATA_DIR=data_dir()
DB_PATH=DATA_DIR/"punto8.db"
SCHEMA="""
PRAGMA foreign_keys=ON;
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY,sku TEXT UNIQUE NOT NULL,barcode TEXT UNIQUE,name TEXT NOT NULL,category TEXT DEFAULT 'General',cost REAL DEFAULT 0,price REAL NOT NULL,stock REAL DEFAULT 0,min_stock REAL DEFAULT 0,unit TEXT DEFAULT 'Pza',active INTEGER DEFAULT 1,created_at TEXT);
CREATE TABLE IF NOT EXISTS customers(id INTEGER PRIMARY KEY,name TEXT NOT NULL,phone TEXT,email TEXT,address TEXT,notes TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS suppliers(id INTEGER PRIMARY KEY,name TEXT NOT NULL,phone TEXT,email TEXT,address TEXT,notes TEXT,created_at TEXT);
CREATE TABLE IF NOT EXISTS sales(id INTEGER PRIMARY KEY,ticket TEXT UNIQUE,created_at TEXT,customer_id INTEGER REFERENCES customers(id),subtotal REAL,discount REAL,tax REAL,total REAL,payment_method TEXT,received REAL,change_due REAL,status TEXT DEFAULT 'Completada');
CREATE TABLE IF NOT EXISTS sale_items(id INTEGER PRIMARY KEY,sale_id INTEGER REFERENCES sales(id),product_id INTEGER REFERENCES products(id),sku TEXT,name TEXT,quantity REAL,unit_price REAL,cost REAL,line_total REAL);
CREATE TABLE IF NOT EXISTS stock_movements(id INTEGER PRIMARY KEY,created_at TEXT,product_id INTEGER REFERENCES products(id),movement_type TEXT,quantity REAL,reference TEXT,notes TEXT);
CREATE TABLE IF NOT EXISTS purchases(id INTEGER PRIMARY KEY,supplier_id INTEGER REFERENCES suppliers(id),created_at TEXT,reference TEXT,total REAL,status TEXT DEFAULT 'Recibida');
CREATE TABLE IF NOT EXISTS purchase_items(id INTEGER PRIMARY KEY,purchase_id INTEGER REFERENCES purchases(id),product_id INTEGER REFERENCES products(id),quantity REAL,unit_cost REAL,line_total REAL);
CREATE TABLE IF NOT EXISTS cash_sessions(id INTEGER PRIMARY KEY,opened_at TEXT,closed_at TEXT,opening_amount REAL,closing_amount REAL,expected_amount REAL,difference REAL,status TEXT DEFAULT 'Abierta');
CREATE TABLE IF NOT EXISTS cash_movements(id INTEGER PRIMARY KEY,session_id INTEGER REFERENCES cash_sessions(id),created_at TEXT,movement_type TEXT,amount REAL,description TEXT);
CREATE TABLE IF NOT EXISTS audit_log(id INTEGER PRIMARY KEY,created_at TEXT,action TEXT,detail TEXT);
"""
class Database:
    def __init__(self,path=DB_PATH):
        self.path=Path(path); self.path.parent.mkdir(parents=True,exist_ok=True)
        with self.connect() as c:
            c.executescript(SCHEMA)
            c.execute("INSERT OR IGNORE INTO settings VALUES('business_name','Punto8')")
            if not c.execute("SELECT COUNT(*) FROM products").fetchone()[0]:
                c.executemany("INSERT INTO products(sku,name,category,cost,price,stock,min_stock,created_at) VALUES(?,?,?,?,?,?,?,?)",[
                ('DEMO-001','Agua natural 1 L','Bebidas',8,14,30,5,now()),('DEMO-002','Refresco 600 ml','Bebidas',11,18,24,5,now()),('DEMO-003','Galletas','Abarrotes',9,16,20,4,now()),('DEMO-004','Detergente 850 g','Limpieza',25,39,12,3,now())])
    @contextmanager
    def connect(self):
        c=sqlite3.connect(self.path,timeout=20); c.row_factory=sqlite3.Row; c.execute("PRAGMA foreign_keys=ON")
        try: yield c; c.commit()
        except: c.rollback(); raise
        finally: c.close()
    def rows(self,q,args=()):
        with self.connect() as c:return [dict(r) for r in c.execute(q,args).fetchall()]
    def scalar(self,q,args=()):
        with self.connect() as c:return c.execute(q,args).fetchone()[0]
    def log(self,a,d=''):
        with self.connect() as c:c.execute("INSERT INTO audit_log(created_at,action,detail) VALUES(?,?,?)",(now(),a,d))
    def save_product(self,d,pid=None):
        with self.connect() as c:
            if pid:
                old=c.execute("SELECT stock FROM products WHERE id=?",(pid,)).fetchone()
                c.execute("UPDATE products SET sku=?,barcode=?,name=?,category=?,cost=?,price=?,stock=?,min_stock=?,unit=? WHERE id=?",(d['sku'],d['barcode'],d['name'],d['category'],d['cost'],d['price'],d['stock'],d['min_stock'],d['unit'],pid))
                diff=d['stock']-old['stock']
                if diff:c.execute("INSERT INTO stock_movements VALUES(NULL,?,?,?,?,?,?)",(now(),pid,'Ajuste',diff,'Edición','Cambio desde ficha'))
            else:
                cur=c.execute("INSERT INTO products(sku,barcode,name,category,cost,price,stock,min_stock,unit,created_at) VALUES(?,?,?,?,?,?,?,?,?,?)",(d['sku'],d['barcode'],d['name'],d['category'],d['cost'],d['price'],d['stock'],d['min_stock'],d['unit'],now()))
                if d['stock']:c.execute("INSERT INTO stock_movements VALUES(NULL,?,?,?,?,?,?)",(now(),cur.lastrowid,'Inicial',d['stock'],'Alta','Existencia inicial'))
        self.log('Producto guardado',d['name'])
    def save_contact(self,table,d):
        if table not in ('customers','suppliers'):raise ValueError('Tabla inválida')
        with self.connect() as c:c.execute(f"INSERT INTO {table}(name,phone,email,address,notes,created_at) VALUES(?,?,?,?,?,?)",(d['name'],d['phone'],d['email'],d['address'],d['notes'],now()))
    def checkout(self,cart,payment,received,customer=None,discount=0):
        with self.connect() as c:
            subtotal=sum(x['price']*x['quantity'] for x in cart)
            if discount<0 or discount>subtotal:raise ValueError('Descuento inválido')
            total=round(subtotal-discount,2)
            for x in cart:
                p=c.execute("SELECT * FROM products WHERE id=? AND active=1",(x['id'],)).fetchone()
                if not p or p['stock']<x['quantity']:raise ValueError('Existencia insuficiente: '+x['name'])
            if payment=='Efectivo' and received<total:raise ValueError('El efectivo recibido no cubre el total')
            change=max(0,received-total) if payment=='Efectivo' else 0
            ticket='P8-'+datetime.now().strftime('%Y%m%d-%H%M%S-%f')
            sid=c.execute("INSERT INTO sales(ticket,created_at,customer_id,subtotal,discount,tax,total,payment_method,received,change_due) VALUES(?,?,?,?,?,?,?,?,?,?)",(ticket,now(),customer,subtotal,discount,0,total,payment,received,change)).lastrowid
            for x in cart:
                p=c.execute("SELECT * FROM products WHERE id=?",(x['id'],)).fetchone(); line=x['price']*x['quantity']
                c.execute("INSERT INTO sale_items(sale_id,product_id,sku,name,quantity,unit_price,cost,line_total) VALUES(?,?,?,?,?,?,?,?)",(sid,p['id'],p['sku'],p['name'],x['quantity'],x['price'],p['cost'],line))
                c.execute("UPDATE products SET stock=stock-? WHERE id=?",(x['quantity'],p['id']))
                c.execute("INSERT INTO stock_movements VALUES(NULL,?,?,?,?,?,?)",(now(),p['id'],'Venta',-x['quantity'],ticket,'Salida por venta'))
            cash=c.execute("SELECT id FROM cash_sessions WHERE status='Abierta' ORDER BY id DESC LIMIT 1").fetchone()
            if cash and payment=='Efectivo':c.execute("INSERT INTO cash_movements(session_id,created_at,movement_type,amount,description) VALUES(?,?,?,?,?)",(cash['id'],now(),'Venta',total,ticket))
        self.log('Venta',ticket);return {'ticket':ticket,'total':total,'change':change}
    def stock(self,pid,qty,kind,notes=''):
        with self.connect() as c:
            p=c.execute("SELECT stock FROM products WHERE id=?",(pid,)).fetchone()
            if not p or p['stock']+qty<0:raise ValueError('Existencia insuficiente')
            c.execute("UPDATE products SET stock=stock+? WHERE id=?",(qty,pid))
            c.execute("INSERT INTO stock_movements VALUES(NULL,?,?,?,?,?,?)",(now(),pid,kind,qty,'Manual',notes))
    def purchase(self,supplier,ref,pid,qty,cost):
        with self.connect() as c:
            p=c.execute("SELECT id FROM products WHERE id=?",(pid,)).fetchone()
            if not p:raise ValueError('Producto no encontrado')
            total=qty*cost; oid=c.execute("INSERT INTO purchases(supplier_id,created_at,reference,total) VALUES(?,?,?,?)",(supplier,now(),ref,total)).lastrowid
            c.execute("INSERT INTO purchase_items(purchase_id,product_id,quantity,unit_cost,line_total) VALUES(?,?,?,?,?)",(oid,pid,qty,cost,total))
            c.execute("UPDATE products SET stock=stock+?,cost=? WHERE id=?",(qty,cost,pid))
            c.execute("INSERT INTO stock_movements VALUES(NULL,?,?,?,?,?,?)",(now(),pid,'Compra',qty,ref,'Recepción'))
    def open_cash(self,amount):
        if self.scalar("SELECT COUNT(*) FROM cash_sessions WHERE status='Abierta'"):raise ValueError('Ya hay una caja abierta')
        with self.connect() as c:c.execute("INSERT INTO cash_sessions(opened_at,opening_amount) VALUES(?,?)",(now(),amount))
    def cash_move(self,kind,amount,desc):
        s=self.rows("SELECT id FROM cash_sessions WHERE status='Abierta' ORDER BY id DESC LIMIT 1")
        if not s:raise ValueError('Primero abre caja')
        with self.connect() as c:c.execute("INSERT INTO cash_movements(session_id,created_at,movement_type,amount,description) VALUES(?,?,?,?,?)",(s[0]['id'],now(),kind,amount,desc))
    def close_cash(self,counted):
        with self.connect() as c:
            s=c.execute("SELECT * FROM cash_sessions WHERE status='Abierta' ORDER BY id DESC LIMIT 1").fetchone()
            if not s:raise ValueError('No hay caja abierta')
            ms=c.execute("SELECT movement_type,amount FROM cash_movements WHERE session_id=?",(s['id'],)).fetchall()
            expected=s['opening_amount']+sum(m['amount'] if m['movement_type'] in ('Venta','Entrada') else -m['amount'] for m in ms)
            diff=counted-expected
            c.execute("UPDATE cash_sessions SET closed_at=?,closing_amount=?,expected_amount=?,difference=?,status='Cerrada' WHERE id=?",(now(),counted,expected,diff,s['id']))
            return expected,diff
    def backup(self):
        dest=DATA_DIR/('Punto8_respaldo_'+datetime.now().strftime('%Y%m%d_%H%M%S')+'.db')
        with self.connect() as src:
            out=sqlite3.connect(dest);src.backup(out);out.close()
        return dest
