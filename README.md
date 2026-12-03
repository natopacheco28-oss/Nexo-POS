# Nexo POS — Sistema de Punto de Venta

Aplicación de escritorio **Windows** para pequeño y mediano comercio en México.
Python 3.12 + PySide6 (Qt 6) + SQLite, **100 % offline**, sin servicios en la nube.

## Stack

- **Python 3.12** · **PySide6 (Qt 6)** con widgets custom dibujados en `QPainter`
- **SQLite** en modo WAL, `PRAGMA foreign_keys=ON`, acceso por repositorios (SQL explícito)
- **Pydantic** para validación de modelos · **pytest + pytest-qt** · **ruff**
- **PyInstaller** (`--onedir`) para el `.exe`

## Arquitectura

Capas con dependencias en una sola dirección: **UI → servicios → repositorios → base**.

```
pos/
  app/              # arranque, inyección de dependencias (AppContainer)
  domain/           # modelos y reglas puras (sin Qt ni SQL); dinero en centavos
  services/         # casos de uso: venta, cobro, inventario, caja
  data/             # repositorios, migraciones versionadas, respaldos
  ui/
    design_system/  # tokens, tema y componentes base (QPainter)
    screens/        # venta, catálogo, inventario, caja
    widgets/        # tarjeta de producto, ticket, teclado, toasts, rejilla virtualizada
  hardware/         # impresora ESC/POS, lector de código, cajón de dinero
tests/
.github/workflows/  # ci.yml, build.yml, dependabot
```

## Reglas de ingeniería

- **Dinero en centavos enteros** (nunca float). Redondeo y IVA centralizados en `pos/domain/money.py`.
- **Venta atómica**: ticket, partidas, pagos, movimientos de inventario y bitácora se guardan juntos o no se guarda nada.
- **Migraciones versionadas** con tabla `schema_version`.
- **Respaldos automáticos** al cerrar turno e al iniciar la app, rotación a los últimos 30.
- **Datos fuera de la instalación**: `%APPDATA%\NexoPOS` por defecto, o junto al `.exe` en modo portable (archivo `portable.flag`).
- **Log rotativo** para excepciones no controladas; la UI nunca bloquea el hilo principal (impresión, respaldos y reportes van en `QThreadPool`).

## Desarrollo (Windows 10/11, Python 3.12)

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

Pruebas:

```powershell
set QT_QPA_PLATFORM=offscreen
pytest -q
```

## GitHub Actions

- **`ci.yml`** — push/PR sobre `windows-latest`: ruff, pytest con `QT_QPA_PLATFORM=offscreen`, cobertura mínima 80 % en `domain/` y `services/`.
- **`build.yml`** — al crear etiqueta `v*`: PyInstaller (`--onedir`, ícono, fuentes), empaqueta `.zip` + instalador Inno Setup, publica Release. También `workflow_dispatch` para subir el `.exe` como artefacto.
- **Dependabot** — actualizaciones semanales de pip y GitHub Actions.

## Antes de operación comercial

Esta entrega implementa el núcleo vendible (Fase 1). Validar con periféricos reales
(impresora térmica, lector de código, cajón), impuestos configurables, autenticación
con roles y multi-terminal antes de producción.
