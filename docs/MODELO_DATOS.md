# Modelo de datos — Nexo POS

Base: SQLite en modo WAL, `PRAGMA foreign_keys=ON`. Todas las tablas se crean por
migraciones versionadas (`schema_version`). El dinero se almacena en **centavos enteros**.

## Tablas

### `settings`
Almacén llave-valor de configuración.

| Campo      | Tipo | Clave          |
|------------|------|---------------|
| `key`      | TEXT | PRIMARY KEY   |
| `value`    | TEXT | NOT NULL      |

### `categories`
Categorías del catálogo.

| Campo       | Tipo    | Clave          |
|-------------|---------|---------------|
| `id`        | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `name`      | TEXT    | NOT NULL, UNIQUE |
| `icon`      | TEXT    |                |
| `sort_order`| INTEGER | NOT NULL DEFAULT 0 |
| `created_at`| TEXT    | NOT NULL |

### `products`
Catálogo de productos.

| Campo         | Tipo    | Clave          |
|---------------|---------|---------------|
| `id`          | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `sku`         | TEXT    | NOT NULL UNIQUE |
| `barcode`     | TEXT    | UNIQUE         |
| `name`        | TEXT    | NOT NULL       |
| `category_id` | INTEGER | FK → categories(id) |
| `cost_cents`  | INTEGER | NOT NULL DEFAULT 0 |
| `price_cents` | INTEGER | NOT NULL       |
| `stock`       | INTEGER | NOT NULL DEFAULT 0 |
| `min_stock`   | INTEGER | NOT NULL DEFAULT 0 |
| `unit`        | TEXT    | NOT NULL DEFAULT 'Pza' |
| `image_path`  | TEXT    |                |
| `status`      | TEXT    | NOT NULL DEFAULT 'active' |
| `created_at` / `updated_at` | TEXT | NOT NULL |

Índices: `ix_products_category`, `ix_products_barcode`.

### `customers` / `suppliers`
Directorios de contactos (misma forma).

| Campo        | Tipo | Clave |
|--------------|------|-------|
| `id`         | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `name`       | TEXT | NOT NULL |
| `phone`/`email`/`address`/`notes` | TEXT | |
| `created_at` | TEXT | NOT NULL |

### `sales`
Ticket de venta (registro aggregate).

| Campo            | Tipo | Clave |
|------------------|------|-------|
| `id`             | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `ticket_number`  | TEXT | NOT NULL UNIQUE |
| `created_at`     | TEXT | NOT NULL |
| `customer_id`    | INTEGER | FK → customers(id) |
| `status`         | TEXT | NOT NULL DEFAULT 'completed' |
| `subtotal_cents` | INTEGER | NOT NULL DEFAULT 0 |
| `discount_cents` | INTEGER | NOT NULL DEFAULT 0 |
| `tax_cents`      | INTEGER | NOT NULL DEFAULT 0 |
| `total_cents`    | INTEGER | NOT NULL |
| `change_cents`   | INTEGER | NOT NULL DEFAULT 0 |
| `payment_summary`| TEXT | NOT NULL DEFAULT '' |

Índice: `ix_sales_created` sobre `created_at`.

### `sale_items`
Partidas del ticket.

| Campo               | Tipo | Clave |
|---------------------|------|-------|
| `id`                | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `sale_id`           | INTEGER | FK → sales(id) ON DELETE CASCADE |
| `product_id`        | INTEGER | FK → products(id) |
| `sku`, `name`       | TEXT | NOT NULL |
| `quantity`          | INTEGER | NOT NULL |
| `unit_price_cents`  | INTEGER | NOT NULL |
| `cost_cents`        | INTEGER | NOT NULL DEFAULT 0 |
| `discount_cents`    | INTEGER | NOT NULL DEFAULT 0 |
| `line_total_cents`  | INTEGER | NOT NULL |

Índice: `ix_sale_items_sale` sobre `sale_id`.

### `payments`
Pagos del ticket (soporta pago mixto por registros).

| Campo         | Tipo | Clave |
|---------------|------|-------|
| `id`          | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `sale_id`     | INTEGER | FK → sales(id) ON DELETE CASCADE |
| `method`      | TEXT | NOT NULL |
| `amount_cents`| INTEGER | NOT NULL |
| `reference`   | TEXT | |

Índice: `ix_payments_sale` sobre `sale_id`.

### `stock_movements`
Trazabilidad de inventario.

| Campo        | Tipo | Clave |
|--------------|------|-------|
| `id`         | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `created_at` | TEXT | NOT NULL |
| `product_id` | INTEGER | FK → products(id) |
| `kind`       | TEXT | NOT NULL (purchase, adjustment_in, adjustment_out, sale, opening) |
| `quantity`   | INTEGER | NOT NULL (signo: + entrada, - salida) |
| `reference`  | TEXT | |
| `notes`      | TEXT | |

Índice: `ix_stock_movements_product` sobre `product_id`.

### `cash_sessions`
Turnos de caja.

| Campo               | Tipo | Clave |
|---------------------|------|-------|
| `id`                | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `opened_at`         | TEXT | NOT NULL |
| `closed_at`         | TEXT | |
| `opening_cents`     | INTEGER | NOT NULL DEFAULT 0 |
| `counted_cents`     | INTEGER | |
| `expected_cents`    | INTEGER | |
| `difference_cents`  | INTEGER | |
| `status`            | TEXT | NOT NULL DEFAULT 'open' |

### `cash_movements`
Movimientos de efectivo en un turno.

| Campo         | Tipo | Clave |
|---------------|------|-------|
| `id`          | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `session_id`  | INTEGER | FK → cash_sessions(id) ON DELETE CASCADE |
| `created_at`  | TEXT | NOT NULL |
| `kind`        | TEXT | NOT NULL (Venta, Entrada, Retiro) |
| `amount_cents`| INTEGER | NOT NULL |
| `description` | TEXT | |

Índice: `ix_cash_movements_session` sobre `session_id`.

### `held_sales`
Ventas en espera (pausadas y recuperables). Migración v2.

| Campo          | Tipo | Clave |
|----------------|------|-------|
| `id`           | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `cart_payload` | TEXT | NOT NULL (JSON del carrito) |
| `total_cents`  | INTEGER | NOT NULL |
| `created_at` / `updated_at` | TEXT | NOT NULL |

### `audit_log`
Bitácora de auditoría.

| Campo         | Tipo | Clave |
|---------------|------|-------|
| `id`          | INTEGER | PRIMARY KEY AUTOINCREMENT |
| `created_at`  | TEXT | NOT NULL |
| `action`      | TEXT | NOT NULL |
| `detail`      | TEXT | |

### `schema_version`
Control de migraciones aplicadas.

| Campo         | Tipo | Clave |
|---------------|------|-------|
| `version`     | INTEGER | PRIMARY KEY |
| `applied_at`  | TEXT | NOT NULL |
