# Arquitectura — Nexo POS

## Decisiones técnicas clave

### 1. SQL explícito (sqlite3) en lugar de ORM
Se usa SQL explícito en la capa de repositorios. Justificación: control total sobre
las transacciones atómicas del cobro, consultas de catálogo y reportes, y menor
peso que un ORM. Los modelos de Pydantic validan y representan la realidad del negocio;
los repositorios hacen la adaptación fila ↔ modelo.

### 2. Dinero en centavos enteros
Toda cantidad es `int` centavos. `pos/domain/money.py` centraliza conversión,
redondeo (half-up) y formato. El IVA se calcula sobre la base neta en centavos,
evitando errores de precisión de `float`.

### 3. Venta atómica con transacción compuesta
`SaleService.checkout` abre una conexión, hace `BEGIN IMMEDIATE`, y llama a los
repositorios **pasando la misma conexión** (`conn=`), de modo que el ticket,
partidas, pagos, movimientos de inventario y bitácora se commitean o rollbackean
junto. Nada parcial queda guardado.

### 4. Migraciones versionadas
`pos/data/migrations.py` define una lista ordenada `(versión, SQL)`. Sobre una tabla
`schema_version` se aplican solo las pendientes. Una migración publicada no se edita;
si cambia el esquema, se agrega una nueva.

### 5. Base fuera de la instalación
`%APPDATA%\NexoPOS` por defecto (o XDG en Linux/macOS). Modo portable activado por
archivo `portable.flag` junto al `.exe`. Respaldos rotan a los últimos 30.

### 6. UI como sistema de renderizado
`pos/ui/design_system/tokens.py` es la única fuente de colores, espaciado, tipografía
y motion. El stylesheet se genera dinámicamente de los tokens, con un segundo
conjunto para tema oscuro intercambiable en caliente. Los widgets custom
(`ProductCard`, `NumericKeypad`, `TicketView`, `Toast`) dibujan con `QPainter`
con antialiasing y soporte HiDPI. La rejilla `ProductGridView` solo instancia
tarjetas de la ventana visible (virtualización) para mantener 60 fps con 5000 productos.

### 7. La UI nunca bloquea
Impresión, respaldos y reportes pesados se delegan a hilos (`QThreadPool`). Los
errores no controlados se registran en log rotativo y muestran un aviso amable,
sin cierres bruscos.

## Direcciones de dependencia

```
pos/ui/  →  pos/services/  →  pos/data/  →  SQLite
                ↑
            pos/domain/  (no depende de nadie)
```

`pos/domain` es puro (sin Qt, sin SQL). `pos/app/container.py` inyecta todas las
dependencias a la UI, que solo conoce `AppContainer`.
