# Punto8 — Sistema POS

Sistema de punto de venta de escritorio para Windows, desarrollado en Python y PySide6. Interfaz clara, operación local y arquitectura modular.

![Punto8 Sistema POS](assets/punto8-logo.webp)

## Primera entrega

- Interfaz de escritorio clara con navegación lateral y marca Punto8.
- Punto de venta con búsqueda de catálogo, carrito y cálculo de total.
- Cobro local con efectivo, tarjeta y transferencia.
- Persistencia SQLite en la carpeta de datos del usuario.
- Registro inicial de productos de muestra, editable desde el módulo Productos.
- Descuento de existencias al completar una venta, dentro de una transacción.
- Prueba de persistencia de productos, ventas y partidas.
- Workflow de GitHub Actions para pruebas y compilación Windows.

## Requisitos
- Windows 10/11 de 64 bits.
- Python 3.12 o superior.

## Ejecutar en desarrollo
```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python main.py
```

## Pruebas
```powershell
python -m pytest -q
```

## Compilación
El workflow `.github/workflows/build-windows.yml` ejecuta las pruebas y compila el ejecutable Punto8 con PyInstaller. El artefacto se publica como `Punto8-Windows`.

## Base de datos
La base SQLite se guarda en `%LOCALAPPDATA%/Punto8/punto8.db` en Windows, fuera de la carpeta del ejecutable.

## Alcance de esta primera entrega
Esta es una base funcional inicial para comenzar a evolucionar el producto. Todavía no incluye cierre de caja, impresión térmica, roles/permisos, impuestos configurables, compras, proveedores, clientes, devoluciones, caducidades ni respaldos automáticos. Esos módulos deben incorporarse y probarse antes de considerar Punto8 listo para operación comercial.
