# Fuentes

La app busca tipografía **Inter** en esta carpeta (`*.ttf`) y la carga al
arrancar (`pos/app/application.py::register_fonts`). Si no encuentra la
fuente, usa **Segoe UI** como respaldo, que está disponible en todo Windows
10/11.

Para incluir Inter en el proyecto:

1. Descarga el paquete oficial: <https://github.com/rsms/inter/releases>
2. Extrae `Inter-Regular.ttf` y `Inter-Medium.ttf`.
3. Copia ambos archivos a esta carpeta (`assets/fonts/`).

Los pesos usados por el sistema de diseño son **400** (regular) y **500**
(medium). El stylesheet declara la familia como
`Inter, Segoe UI, sans-serif`, así que el cambio es transparente.
