"""Interfaz principal clara de Punto8 Sistema POS."""
from decimal import Decimal
from pathlib import Path
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QLabel,
    QPushButton, QFrame, QLineEdit, QGridLayout, QScrollArea, QTableWidget,
    QTableWidgetItem, QMessageBox, QComboBox, QStackedWidget, QHeaderView, QInputDialog)
from .database import SessionLocal, Product, Sale, SaleItem

STYLE = """
QMainWindow, QWidget { background:#F5F7FB; color:#172033; font-family:'Inter','Segoe UI'; font-size:14px; }
QFrame#Sidebar { background:#FFFFFF; border-right:1px solid #E2E8F0; }
QLabel#Brand { color:#172033; font-size:17px; font-weight:800; padding:8px; }
QLabel#PageTitle { font-size:25px; font-weight:750; color:#172033; }
QFrame#Panel, QFrame#ProductCard { background:#FFFFFF; border:1px solid #E2E8F0; border-radius:12px; }
QPushButton { background:#FFFFFF; border:1px solid #E2E8F0; border-radius:8px; padding:10px 14px; color:#263449; font-weight:600; }
QPushButton:hover { background:#FFF7ED; border-color:#E9B35B; }
QPushButton#Primary { background:#172033; color:white; border:0; padding:13px 18px; }
QPushButton#Primary:hover { background:#263449; }
QLineEdit, QComboBox { background:white; border:1px solid #CBD5E1; border-radius:8px; padding:10px; min-height:20px; }
QTableWidget { background:white; border:0; gridline-color:#F1F5F9; selection-background-color:#FDECCB; selection-color:#172033; }
QHeaderView::section { background:#F8FAFC; border:0; padding:10px; color:#64748B; font-weight:700; }
"""

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Punto8 | Sistema POS")
        self.resize(1440, 900)
        self.setMinimumSize(1100, 700)
        self.cart: dict[int, dict] = {}
        self.setStyleSheet(STYLE)
        root = QWidget()
        layout = QHBoxLayout(root); layout.setContentsMargins(0,0,0,0); layout.setSpacing(0)
        sidebar = QFrame(); sidebar.setObjectName("Sidebar"); sidebar.setFixedWidth(220)
        side = QVBoxLayout(sidebar); side.setContentsMargins(12,12,12,18)
        logo = QLabel(); logo.setAlignment(Qt.AlignCenter)
        logo_path = Path(__file__).resolve().parent.parent / "assets" / "punto8-logo.webp"
        pixmap = QPixmap(str(logo_path))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToWidth(190, Qt.SmoothTransformation))
        else:
            logo.setText("Punto8")
            logo.setObjectName("Brand")
        side.addWidget(logo)
        self.stack = QStackedWidget()
        for title, index in [("▦  Resumen",0),("🛒  Punto de venta",1),("▣  Productos",2)]:
            btn=QPushButton(title); btn.setMinimumHeight(46); btn.clicked.connect(lambda checked=False,i=index:self.stack.setCurrentIndex(i)); side.addWidget(btn)
        side.addStretch()
        foot=QLabel("SISTEMA POS\nOperación local y segura"); foot.setStyleSheet("color:#64748B;padding:12px;"); side.addWidget(foot)
        layout.addLayout(side)
        self.dashboard = self._dashboard_page()
        self.pos = self._pos_page()
        self.products = self._products_page()
        self.stack.addWidget(self.dashboard); self.stack.addWidget(self.pos); self.stack.addWidget(self.products)
        layout.addWidget(self.stack,1)
        self.setCentralWidget(root)
        self.refresh_products(); self.refresh_dashboard()

    def _heading(self, title, subtitle):
        box=QVBoxLayout(); label=QLabel(title); label.setObjectName("PageTitle"); box.addWidget(label)
        sub=QLabel(subtitle); sub.setStyleSheet("color:#64748B"); box.addWidget(sub); return box

    def _dashboard_page(self):
        page=QWidget(); outer=QVBoxLayout(page); outer.setContentsMargins(28,24,28,24)
        outer.addLayout(self._heading("Resumen", "Vista general de la operación comercial"))
        self.metrics=QLabel(); self.metrics.setStyleSheet("font-size:18px;background:white;border:1px solid #E2E8F0;border-radius:12px;padding:24px;")
        outer.addWidget(self.metrics); outer.addStretch(); return page

    def refresh_dashboard(self):
        with SessionLocal() as s:
            sales=s.query(Sale).all()
            total=sum((Decimal(str(x.total)) for x in sales),Decimal("0"))
            count=len(sales); stock=s.query(Product).count()
        self.metrics.setText(f"VENTAS REGISTRADAS     {count}\n\nINGRESOS ACUMULADOS     $ {total:,.2f} MXN\n\nPRODUCTOS EN CATÁLOGO     {stock}")

    def _pos_page(self):
        page=QWidget(); outer=QVBoxLayout(page); outer.setContentsMargins(24,20,24,20)
        outer.addLayout(self._heading("Punto de venta", "Busca productos, agrégalos a la venta y cobra"))
        search=QLineEdit(); search.setPlaceholderText("Buscar por nombre o código de producto…"); search.textChanged.connect(self.refresh_products)
        outer.addWidget(search); self.search=search
        body=QHBoxLayout(); outer.addLayout(body,1)
        self.catalog=QGridLayout(); catalog_widget=QWidget(); catalog_widget.setLayout(self.catalog)
        scroll=QScrollArea(); scroll.setWidgetResizable(True); scroll.setWidget(catalog_widget); scroll.setFrameShape(QFrame.NoFrame)
        body.addWidget(scroll,3)
        panel=QFrame(); panel.setObjectName("Panel"); panel.setMinimumWidth(370); pv=QVBoxLayout(panel)
        pv.addWidget(QLabel("VENTA ACTUAL"))
        self.cart_table=QTableWidget(0,4); self.cart_table.setHorizontalHeaderLabels(["Producto","Cant.","Precio",""]); self.cart_table.horizontalHeader().setSectionResizeMode(0,QHeaderView.Stretch); self.cart_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.ResizeToContents); self.cart_table.horizontalHeader().setSectionResizeMode(2,QHeaderView.ResizeToContents); self.cart_table.horizontalHeader().setSectionResizeMode(3,QHeaderView.ResizeToContents); self.cart_table.verticalHeader().setVisible(False)
        pv.addWidget(self.cart_table,1)
        self.total_label=QLabel("Total: $0.00 MXN"); self.total_label.setStyleSheet("font-size:25px;font-weight:800;color:#B7791F;padding:12px;"); pv.addWidget(self.total_label)
        self.payment=QComboBox(); self.payment.addItems(["Efectivo","Tarjeta","Transferencia"]); pv.addWidget(self.payment)
        charge=QPushButton("COBRAR  (F10)"); charge.setObjectName("Primary"); charge.clicked.connect(self.checkout); pv.addWidget(charge)
        clear=QPushButton("Vaciar venta"); clear.clicked.connect(self.clear_cart); pv.addWidget(clear)
        body.addWidget(panel,2)
        return page

    def refresh_products(self):
        if not hasattr(self,"catalog"): return
        while self.catalog.count():
            item=self.catalog.takeAt(0)
            if item.widget(): item.widget().deleteLater()
        term=self.search.text().strip().lower() if hasattr(self,"search") else ""
        with SessionLocal() as s:
            products=s.query(Product).order_by(Product.name).all()
            rows=[(p.id,p.name,p.sku,str(p.price),p.stock) for p in products if term in p.name.lower() or term in p.sku.lower()]
        for i,(pid,name,sku,price,stock) in enumerate(rows):
            card=QFrame(); card.setObjectName("ProductCard"); v=QVBoxLayout(card)
            symbol=QLabel("▦"); symbol.setAlignment(Qt.AlignCenter); symbol.setStyleSheet("font-size:34px;color:#B7791F;background:#FFF7ED;border-radius:8px;padding:14px;"); v.addWidget(symbol)
            n=QLabel(name); n.setWordWrap(True); n.setStyleSheet("font-weight:700"); v.addWidget(n)
            v.addWidget(QLabel(f"SKU: {sku}")); v.addWidget(QLabel(f"$ {Decimal(price):,.2f} MXN"))
            stock_label=QLabel(f"{stock} disponibles"); stock_label.setStyleSheet("color:#16A34A" if stock>0 else "color:#DC2626"); v.addWidget(stock_label)
            add=QPushButton("Agregar"); add.setEnabled(stock>0); add.clicked.connect(lambda checked=False,x=pid:self.add_to_cart(x)); v.addWidget(add)
            self.catalog.addWidget(card,i//3,i%3)

    def add_to_cart(self, product_id):
        with SessionLocal() as s:
            p=s.get(Product,product_id)
            if not p: return
            current=self.cart.get(product_id,{}).get("quantity",0)
            if current+1>p.stock:
                QMessageBox.warning(self,"Existencia insuficiente","No hay suficiente existencia para agregar otra unidad."); return
            self.cart[product_id]={"name":p.name,"price":Decimal(str(p.price)),"quantity":current+1}
        self.refresh_cart()

    def refresh_cart(self):
        self.cart_table.setRowCount(len(self.cart))
        total=Decimal("0")
        for row,(pid,item) in enumerate(self.cart.items()):
            total+=item["price"]*item["quantity"]
            self.cart_table.setItem(row,0,QTableWidgetItem(item["name"]))
            self.cart_table.setItem(row,1,QTableWidgetItem(str(item["quantity"])))
            self.cart_table.setItem(row,2,QTableWidgetItem(f"$ {item['price']:.2f}"))
            remove=QPushButton("×"); remove.clicked.connect(lambda checked=False,x=pid:self.remove_item(x)); self.cart_table.setCellWidget(row,3,remove)
        self.total=total; self.total_label.setText(f"Total: $ {total:,.2f} MXN")

    def remove_item(self,pid):
        self.cart.pop(pid,None); self.refresh_cart()

    def clear_cart(self):
        self.cart.clear(); self.refresh_cart()

    def checkout(self):
        if not self.cart:
            QMessageBox.information(self,"Venta vacía","Agrega al menos un producto antes de cobrar."); return
        total=self.total
        method=self.payment.currentText()
        with SessionLocal.begin() as s:
            for pid,item in self.cart.items():
                p=s.get(Product,pid)
                if p is None or p.stock<item["quantity"]:
                    QMessageBox.warning(self,"Existencia modificada",f"No hay existencia suficiente de {item['name']}. La venta no se guardó."); return
            sale=Sale(total=float(total),payment_method=method)
            for pid,item in self.cart.items():
                p=s.get(Product,pid); p.stock-=item["quantity"]
                sale.items.append(SaleItem(product_id=pid,product_name=p.name,quantity=item["quantity"],unit_price=float(item["price"])))
            s.add(sale)
        QMessageBox.information(self,"Venta registrada",f"Venta guardada correctamente.\nTotal: $ {total:,.2f} MXN\nPago: {method}")
        self.clear_cart(); self.refresh_products(); self.refresh_dashboard()

    def _products_page(self):
        page=QWidget(); outer=QVBoxLayout(page); outer.setContentsMargins(24,20,24,24)
        outer.addLayout(self._heading("Productos", "Consulta y administra el catálogo local"))
        self.product_table=QTableWidget(0,5); self.product_table.setHorizontalHeaderLabels(["SKU","Producto","Categoría","Precio","Existencia"]); self.product_table.horizontalHeader().setSectionResizeMode(1,QHeaderView.Stretch); self.product_table.verticalHeader().setVisible(False); outer.addWidget(self.product_table)
        add=QPushButton("＋ Nuevo producto"); add.setObjectName("Primary"); add.clicked.connect(self.create_product); outer.addWidget(add,0,Qt.AlignRight)
        return page

    def refresh_product_table(self):
        with SessionLocal() as s: rows=s.query(Product).order_by(Product.name).all()
        self.product_table.setRowCount(len(rows))
        for i,p in enumerate(rows):
            for j,value in enumerate([p.sku,p.name,p.category,f"$ {p.price:.2f}",str(p.stock)]): self.product_table.setItem(i,j,QTableWidgetItem(str(value)))

    def create_product(self):
        sku,ok=QInputDialog.getText(self,"Nuevo producto","Código / SKU:")
        if not ok or not sku.strip(): return
        name,ok=QInputDialog.getText(self,"Nuevo producto","Nombre:")
        if not ok or not name.strip(): return
        price,ok=QInputDialog.getDouble(self,"Nuevo producto","Precio de venta:",0,0,999999,2)
        if not ok: return
        stock,ok=QInputDialog.getInt(self,"Nuevo producto","Existencia inicial:",0,0,1000000)
        if not ok: return
        try:
            with SessionLocal.begin() as s: s.add(Product(sku=sku.strip(),name=name.strip(),price=price,stock=stock))
        except Exception as exc:
            QMessageBox.critical(self,"No se pudo guardar",f"Verifica que el SKU no esté repetido.\n{exc}"); return
        self.refresh_product_table(); self.refresh_products(); self.refresh_dashboard()

    def showEvent(self,event):
        super().showEvent(event)
        if hasattr(self,"product_table"): self.refresh_product_table()
