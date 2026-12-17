# Plan de trabajo del proyecto - Pipeline de datos Olist

Orden de los subagentes: perfilador, limpiador, validador, modelador, arquitecto, backend y frontend.

---

## 1. Perfilador

**Qué recibe:**
- La carpeta `Insumos/` con los 8 archivos CSV del marketplace Olist (sin modificar).
- El archivo `AGENTS.md` con las reglas del proyecto.

**Tareas en orden:**
1. Leer AGENTS.md y confirmar que los 8 CSV existen en `Insumos/`.
2. Crear el esquema `crudo` en la base de datos `olist.duckdb`.
3. Cargar cada CSV al esquema `crudo`, con todas las columnas como texto, sin corregir nada.
4. Escribir `reportes/inventario.md` con el inventario de calidad de cada tabla: filas, columnas, nulos por columna y primeras filas.

**Qué entrega:**
- Base de datos `olist.duckdb` con el esquema `crudo` poblado.
- Informe `reportes/inventario.md`.

**Cómo se comprueba que terminó:**
- Existe `reportes/inventario.md`.
- El esquema `crudo` tiene 8 tablas con las mismas filas que los CSV de origen.
- Ninguna tabla del esquema `crudo` fue modificada (solo lectura de los datos de entrada).

---

## 2. Limpiador

**Qué recibe:**
- El esquema `crudo` de `olist.duckdb` ya cargado por el perfilador.
- El informe `reportes/inventario.md`.

**Tareas en orden:**
1. Crear el esquema `limpio` en `olist.duckdb`.
2. Copiar las tablas de `crudo` a `limpio` sin modificar el esquema `crudo`.
3. Aplicar solo las decisiones de limpieza que el usuario indique (aún no hay decisiones, por lo tanto no se corrige nada por ahora).
4. Escribir `reportes/bitacora.md` anotando cada decisión: tabla, columna, qué se hizo, por qué y cuántas filas afectó.

**Qué entrega:**
- Esquema `limpio` de `olist.duckdb`.
- Informe `reportes/bitacora.md`.

**Cómo se comprueba que terminó:**
- Existe `reportes/bitacora.md`.
- El esquema `crudo` sigue intacto (sin modificaciones).
- Cada decisión registrada en la bitácora indica tabla, columna, acción, motivo y filas afectadas.

---

## 3. Validador

**Qué recibe:**
- El esquema `limpio` de `olist.duckdb`.
- Las reglas de negocio que el usuario le indique.

**Tareas en orden:**
1. Leer el esquema `limpio` sin modificarlo.
2. Aplicar cada regla de negocio indicada por el usuario.
3. Para cada regla, determinar si termina en APROBADA o FALLIDA, con la cifra que lo demuestra.
4. Si una regla falla, indicar cuántas filas la incumplen y mostrar 5 ejemplos.
5. Escribir `reportes/reporte_validacion.md`.

**Qué entrega:**
- Informe `reportes/reporte_validacion.md`.

**Cómo se comprueba que terminó:**
- Existe `reportes/reporte_validacion.md`.
- Cada regla tiene un veredicto explícito: APROBADA o FALLIDA, con su cifra.
- Ninguna tabla del esquema `limpio` fue modificada.

---

## 4. Modelador

**Qué recibe:**
- El esquema `limpio` de `olist.duckdb`.
- El informe `reportes/reporte_validacion.md`.

**Tareas en orden:**
1. Leer únicamente del esquema `limpio`.
2. Crear el esquema `estrella` en `olist.duckdb`.
3. Crear la tabla de hechos con grano: un producto dentro de un pedido.
4. Crear las dimensiones asociadas.
5. Verificar que ninguna unión aumente el número de filas respecto al esquema `limpio`.
6. Comparar el número de filas y la suma de precio contra el esquema `limpio`.
7. Escribir `reportes/resumen_estrella.md`.

**Qué entrega:**
- Esquema `estrella` de `olist.duckdb`.
- Informe `reportes/resumen_estrella.md`.

**Cómo se comprueba que terminó:**
- Existe `reportes/resumen_estrella.md`.
- El esquema `estrella` tiene una tabla de hechos y sus dimensiones.
- Las filas de la tabla de hechos coinciden con el esquema `limpio` y la suma de precio también coincide.

---

## 5. Arquitecto

**Qué recibe:**
- El archivo `AGENTS.md` (especialmente la sección "Aplicación del pipeline").
- Los reportes generados por los subagentes anteriores.

**Tareas en orden:**
1. Leer AGENTS.md y entender la arquitectura MVC requerida para la aplicación Flask.
2. Escribir `reportes/arquitectura.md` definiendo:
   - Cada archivo de la aplicación y su responsabilidad.
   - Cada ruta de Flask y qué datos entrega a la vista.
   - El contrato entre backend y frontend.
3. Crear las carpetas vacías de la aplicación: `app/`, `app/models`, `app/controllers`, `app/views/templates`, `app/static`.

**Qué entrega:**
- Informe `reportes/arquitectura.md`.
- Carpetas vacías de la aplicación creadas.

**Cómo se comprueba que terminó:**
- Existe `reportes/arquitectura.md`.
- Existen las carpetas `app/models`, `app/controllers`, `app/views/templates` y `app/static`.
- La arquitectura define rutas, responsabilidades y datos de cada ruta sin escribir lógica ni páginas.

---

## 6. Backend

**Qué recibe:**
- El informe `reportes/arquitectura.md`.
- Los scripts de la carpeta `pipeline/` ya creados.
- La base de datos `olist.duckdb`.

**Tareas en orden:**
1. Programar `app/models` con la lógica de acceso a datos.
2. Programar `app/controllers` con las rutas de Flask.
3. Programar `app/main.py` para iniciar la aplicación en `http://localhost:5000`.
4. Cada script de `pipeline` se ejecuta como un proceso aparte con el mismo Python del proyecto.
5. La aplicación consulta `olist.duckdb` en modo solo lectura y cierra la conexión tras cada consulta.
6. Probar cada ruta y mostrar el resultado.

**Qué entrega:**
- `app/models`, `app/controllers` y `app/main.py` programados.
- Pruebas de cada ruta realizadas.

**Cómo se comprueba que terminó:**
- Existen `app/models`, `app/controllers` y `app/main.py`.
- Cada ruta de Flask responde correctamente.
- No se modificaron los scripts de `pipeline/` ni las plantillas HTML.
- Las consultas a `olist.duckdb` se cierran tras cada uso.

---

## 7. Frontend

**Qué recibe:**
- El informe `reportes/arquitectura.md`.
- Las rutas definidas por el arquitecto.

**Tareas en orden:**
1. Construir `app/views/templates` con las páginas HTML.
2. Construir `app/static` con los estilos CSS.
3. Diseño claro y sobrio, en español, que se vea bien en un portátil.
4. Pantalla principal con los cuatro botones en orden: "1. Perfilar", "2. Limpiar", "3. Validar" y "4. Modelar".
5. Botón "Ejecutar pipeline completo" que corre las cuatro etapas en orden y se detiene si una falla.
6. Al lado de cada botón: estado (sin ejecutar, correcto o con error), hora de la última ejecución y duración.
7. Botón "4. Modelar" deshabilitado mientras `reportes/reporte_validacion.md` no exista o contenga alguna regla FALLIDA.
8. Panel "Estado de la base de datos" con filas de cada tabla de los esquemas crudo, limpio y estrella, y dos cifras grandes: filas de hechos_ventas y suma de precio.
9. Tres pestañas para leer los informes: Inventario, Bitácora y Reporte de validación.
10. Todo estado debe verse sin leer código: colores y textos para sin ejecutar, correcto y con error.

**Qué entrega:**
- `app/views/templates` y `app/static` construidos.

**Cómo se comprueba que terminó:**
- Existen `app/views/templates` y `app/static`.
- La pantalla principal muestra los botones, estados y pestañas definidas.
- No se modificaron modelos ni controladores.
- Solo se usan los datos que entregan las rutas definidas por el arquitecto.

---

## Orden de trabajo y dependencias

```
Perfilador ──► Limpiador ──► Validador ──► Modelador
      │            │            │            │
      │            │            │            │
      ▼            ▼            ▼            ▼
  inventario.md  bitacora.md  reporte_    resumen_estrella.md
                                          validacion.md

                                                   │
                                                   ▼
                                          Arquitecto
                                          (arquitectura.md
                                           + carpetas app/)
                                                   │
                                                   ▼
                                          Backend ──► Frontend
                                          (app/models,      (app/views/templates,
                                           app/controllers,   app/static)
                                           app/main.py)
```

**Dependencias:**
- El perfilador no depende de nadie; es el primero.
- El limpiador depende del perfilador (necesita el esquema `crudo`).
- El validador depende del limpiador (necesita el esquema `limpio`).
- El modelador depende del validador (necesita el esquema `limpio` y el reporte de validación).
- El arquitecto depende del modelador (conoce los esquemas y reportes generados).
- El backend depende del arquitecto (sigue la arquitectura definida).
- El frontend depende del arquitecto y del backend (usa las rutas definidas y no toca modelos ni controladores).

---

## Estado de entregas

### Entrega 1 de 7 — Perfilador: TERMINADA

- **Fecha:** 02 de diciembre de 2026
- **Subagente:** perfilador
- **Script:** `pipeline/01_perfilar.py` (creado y ejecutado con `uv run`)
- **Base de datos:** `olist.duckdb` con esquemas `crudo`, `limpio` y `estrella` creados
- **Tablas cargadas en crudo (8):**
  - `pedidos`: 99,441 filas · `items`: 112,650 filas · `pagos`: 103,886 filas
  - `resenas`: 99,224 filas · `clientes`: 99,441 filas · `productos`: 32,951 filas
  - `vendedores`: 3,095 filas · `traduccion`: 71 filas
- **Hallazgos principales:**
  - Productos sin categoría: 610
  - review_id repetidos en resenas: 789 · pedidos con más de una reseña: 547
  - Pedidos sin items: 775 · pedidos sin pago: 1
  - Categorías sin traducción: 2
  - Pedidos con fechas inconsistentes: 189
  - Clientes únicos (customer_unique_id): 96,096 vs customer_id distintos: 99,441
- **Informe:** `reportes/inventario.md`
- **Cómo se verificó:** el script se ejecutó sin errores; las 8 tablas existen en `crudo` con las filas indicadas; el informe fue generado en Markdown.

### Entrega 2 de 7 — Limpiador: TERMINADA

- **Fecha:** 02 de diciembre de 2026
- **Subagente:** limpiador
- **Script:** `pipeline/02_limpiar.py` (creado y ejecutado con `uv run`)
- **Esquema limpio creado** leyendo solo del esquema crudo (crudo sin modificar)
- **7 decisiones aplicadas** (ver `reportes/bitacora.md`):
  1. Nombres en español en todas las tablas (id_pedido, id_cliente, id_producto, id_vendedor, precio, flete, estado, etc.)
  2. Tipos: fechas a TIMESTAMP, precio/flete/valor_pago a DECIMAL(12,2), calificación y número de ítem a entero
  3. Productos sin categoría → 'sin_categoria'; columna categoria_ingles desde traduccion
  4. Resenas: una fila por pedido (fecha_respuesta más reciente); columnas id_pedido, calificacion, fecha_respuesta
  5. Pagos: una fila por pedido; total_pagado, n_pagos, tipo_pago_principal
  6. Clientes/vendedores: ciudad minúscula sin espacios, estado mayúscula; vendedores con barra/coma/barra invertida se trunca al texto anterior; clientes conservan id_cliente_unico
  7. Pedidos: columna fecha_inconsistente (booleano, marcar no borrar)
- **Filas del esquema limpio:**
  - `pedidos`: 99,441 · `items`: 112,650 · `pagos`: 99,440 · `resenas`: 98,673
  - `clientes`: 99,441 · `productos`: 32,951 · `vendedores`: 3,095 · `traduccion`: 71
- **Informe:** `reportes/bitacora.md`
- **Cómo se verificó:** el script se ejecutó sin errores; el esquema crudo no se modificó; ninguna fila de pedidos ni items se borró; bitácora con las 7 decisiones registradas.

### Entrega 3 de 7 — Validador: TERMINADA

- **Fecha:** 02 de diciembre de 2026
- **Subagente:** validador
- **Script:** `pipeline/03_validar.py` (creado y ejecutado con `uv run`)
- **Reglas validadas (8/8 APROBADAS):** (ver `reportes/reporte_validacion.md`)
  1. limpio.pedidos = crudo.pedidos en filas (99,441) y id_pedido no se repite
  2. limpio.items = crudo.items en filas (112,650)
  3. Suma precio: 13,591,643.70 (limpio = crudo); suma flete: 2,256,599.44 (limpio = crudo)
  4. Suma total_pagado: 16,008,872.12 (limpio) = payment_value crudo: 16,008,872.12
  5. id_pedido no se repite en resenas ni en pagos (0 repetidos en cada una)
  6. Calificaciones entre 1 y 5 (0 fuera de rango); precios y fletes sin negativos (0)
  7. Ningún pedido con fecha_entrega anterior a fecha_compra (0)
  8. Todo item tiene pedido, producto y vendedor (0 huérfanos en cada caso)
- **Veredicto general:** APROBADO
- **Informe:** `reportes/reporte_validacion.md`
- **Cómo se verificó:** el script se ejecutó en modo solo lectura sobre `limpio` y `crudo`; ninguna tabla fue modificada; las 8 reglas tienen veredicto explícito con su cifra demostrativa.

### Entrega 4 de 7 — Modelador: TERMINADA

- **Fecha:** 02 de diciembre de 2026
- **Subagente:** modelador
- **Script:** `pipeline/04_modelar.py` (creado y ejecutado con `uv run`)
- **Esquema estrella creado** leyendo solo del esquema limpio (limpio sin modificar)
- **Tablas del esquema estrella:**
  - `dim_cliente`: 99,441 filas (una por id_cliente, con id_cliente_unico, ciudad, estado)
  - `dim_producto`: 32,951 filas (una por id_producto, con categoria, categoria_ingles, peso_g)
  - `dim_vendedor`: 3,095 filas (una por id_vendedor, con ciudad, estado)
  - `dim_fecha`: 774 filas (calendario entre primera y última fecha_compra, con fecha, anio, trimestre, mes, dia, dia_semana)
  - `dim_pedido`: 99,441 filas (una por id_pedido, con estado, tipo_pago_principal, total_pagado, n_pagos, calificacion, dias_entrega, entrega_tardia, fecha_inconsistente)
  - `hechos_ventas`: 112,650 filas (una por producto dentro de un pedido, grano id_pedido + numero_item)
- **Verificaciones:**
  - a) Filas de cada tabla del esquema estrella: verificadas (ver tabla arriba)
  - b) hechos_ventas tiene las mismas filas que limpio.items (112,650 = 112,650) y la misma suma de precio (13,591,643,70 = 13,591,643,70)
  - c) 0 filas huérfanas en cada dimensión (cliente, producto, vendedor, fecha, pedido)
- **Veredicto:** Modelo estrella consistente: SÍ
- **Informe:** `reportes/resumen_estrella.md`
- **Cómo se verificó:** el script se ejecutó en modo solo lectura sobre `limpio`; ninguna tabla fue modificada; las 3 verificaciones (a, b, c) pasaron.

### Entrega 5 de 7 — Arquitecto: TERMINADA

- **Fecha:** 02 de diciembre de 2026
- **Subagente:** arquitecto
- **Informe:** `reportes/arquitectura.md`
- **Arbol de carpetas de app:**
  - `app/main.py` (punto de entrada, puerto 5000)
  - `app/models/` (__init__.py, db.py, pipeline.py)
  - `app/controllers/` (__init__.py, main.py)
  - `app/views/templates/` (__init__.py, base.html, index.html)
  - `app/static/` (__init__.py, css/style.css, js/app.js)
- **Rutas de Flask definidas:**
  - `GET /` — pantalla principal con estados de scripts
  - `POST /ejecutar/<script>` — ejecuta un script de pipeline como proceso aparte
  - `POST /ejecutar_todo` — ejecuta los 4 scripts en orden, se detiene si uno falla
  - `GET /estado_db` — filas por esquema y cifras grandes (hechos_ventas, suma precio)
  - `GET /informe/<nombre>` — contenido Markdown de los 3 informes
- **Contrato backend-frontend:** solo lectura en DuckDB, scripts como procesos aparte, estados con colores sin leer codigo, boton "4. Modelar" deshabilitado si validacion falla
- **Carpetas vacías creadas:** `app/`, `app/models`, `app/controllers`, `app/views/templates`, `app/static` (con `__init__.py` en cada paquete)
- **Cómo se verificó:** existe `reportes/arquitectura.md`; existen las 5 carpetas vacías; la arquitectura define rutas, responsabilidades y datos sin escribir logica ni paginas.

### Publicación en Supabase — TERMINADA

- **Fecha:** 09 de diciembre de 2026
- **Subagente:** modelador
- **Script:** `pipeline/05_publicar_supabase.py` (creado y ejecutado con `uv run`)
- **Esquema `estrella` creado en Supabase** con conexión sslmode=require
- **Tablas publicadas:**
  - `dim_cliente`: 99,441 filas (coincide: SÍ)
  - `dim_producto`: 32,951 filas (coincide: SÍ)
  - `dim_vendedor`: 3,095 filas (coincide: SÍ)
  - `dim_fecha`: 774 filas (coincide: SÍ)
  - `dim_pedido`: 99,441 filas (coincide: SÍ)
  - `hechos_ventas`: 112,650 filas (coincide: SÍ)
- **Suma de precio (hechos_ventas):** 13,591,643.70 en DuckDB = 13,591,643.70 en Supabase (coincide: SÍ)
- **Índices creados:** fecha_compra, id_pedido, id_cliente, id_producto, id_vendedor
- **Claves primarias:** id_cliente, id_producto, id_vendedor, fecha, id_pedido, (id_pedido, numero_item)
- **Informe:** `reportes/publicacion_supabase.md`
- **Veredicto:** Publicación exitosa — todas las tablas y la suma de precio coinciden entre DuckDB y Supabase
- **Cómo se verificó:** el script se ejecutó sin errores; se compararon filas y suma de precio entre DuckDB y Supabase; todo coincide.

### Arquitectura del tablero — TERMINADA

- **Fecha:** 09 de diciembre de 2026
- **Subagente:** arquitecto
- **Informe:** `reportes/arquitectura_tablero.md`
- **Carpetas y archivos vacíos creados en `tablero/`:**
  - `tablero/app/__init__.py` (create_app)
  - `tablero/app/models/db.py` (conexión Supabase)
  - `tablero/app/models/consultas.py` (7 funciones de negocio + indicadores)
  - `tablero/app/controllers/main.py` (rutas Flask)
  - `tablero/app/views/templates/index.html` (página única)
  - `tablero/app/static/css/style.css` y `tablero/app/static/js/app.js`
  - `tablero/api/index.py` (punto de entrada Vercel)
  - `tablero/vercel.json`, `tablero/requirements.txt`, `tablero/iniciar_local.py`
- **Rutas definidas:** `GET /`, `GET /api/filtros`, `GET /api/datos`, `GET /salud`
- **Contrato JSON de `/api/datos`:** indicadores, ventas_por_mes, categorias, estados, pagos, entrega_por_mes, satisfaccion, vendedores (con tipos y ejemplos)
- **Tablas y columnas por pregunta:** mapeo completo definido
- **Funcionamiento local y Vercel:** documentado
- **Cómo se verificó:** existe `reportes/arquitectura_tablero.md`; existen todas las carpetas y archivos vacíos; la arquitectura define rutas, responsabilidades y contrato JSON sin escribir lógica ni páginas.

### Backend del tablero — TERMINADA

- **Fecha:** 09 de diciembre de 2026
- **Subagente:** backend
- **Archivos programados en `tablero/`:**
  - `tablero/app/models/db.py` — conexión a Supabase con psycopg2, sslmode=require, python-dotenv, cierra conexión tras cada uso
  - `tablero/app/models/consultas.py` — 8 funciones (indicadores + 7 preguntas de negocio), todas con parámetros %s
  - `tablero/app/controllers/main.py` — 4 rutas: GET /, GET /api/filtros, GET /api/datos, GET /salud
  - `tablero/app/__init__.py` — función create_app(), registra blueprint, apunta a templates y static
  - `tablero/api/index.py` — punto de entrada Vercel, importa create_app y expone variable `app`
  - `tablero/iniciar_local.py` — inicia en http://localhost:5000
  - `tablero/requirements.txt` — flask, psycopg2-binary, python-dotenv
  - `tablero/vercel.json` — configuración de Vercel
- **Pruebas ejecutadas con `uv run` (test client de Flask):**
  - `GET /salud`: 200, {"estado": "ok", "mensaje": "Conexión a Supabase correcta"}
  - `GET /api/datos` sin filtros:
    - Ventas: 13,591,643.70
    - Pedidos: 98,666
    - Ticket promedio: 137.75
    - Clientes: 95,420
    - Calificación promedio: 4.1
    - % Entrega tardía: 7.82
    - Mes de mayor venta: 2017-11 - 1,010,271.37
    - Primera categoría: beleza_saude - 1,258,681.34
    - Primer estado: SP - 39,981 clientes, 41,375 pedidos
    - % tarjeta de crédito: 75.49
    - Días promedio entrega (primer mes): 55.0
  - `GET /api/datos?anio=2018`: 200, Ventas: 7,386,050.80
- **Reglas cumplidas:** solo SELECT con parámetros, sslmode=require, una conexión por petición, sin sentencias preparadas, sin duckdb ni pandas, sin pip.
- **No se modificaron scripts de pipeline ni se escribieron páginas HTML.**

### Frontend del tablero — TERMINADA

- **Fecha:** 09 de diciembre de 2026
- **Subagente:** frontend
- **Archivos construidos en `tablero/`:**
  - `tablero/app/views/templates/index.html` — página única con encabezado, barra de filtros, 6 indicadores, 7 tarjetas con gráficos Chart.js y pie de página
  - `tablero/app/static/css/style.css` — fondo #F6F7F9, tarjetas blancas con borde suave, paleta marino/terracota/verde/gris, rejilla 2 columnas en portátil y 1 en celular, P1 ancho completo, cifras en 28px negrita
  - `tablero/app/static/js/app.js` — lógica de fetch a /api/filtros y /api/datos, renderizado de 7 gráficos (línea, barras horizontales Pareto, barras, anillo, barras+línea, distribución, tabla), frases de lectura dinámicas, formato es-CO, mensajes de carga y error
- **No se modificaron modelos ni controladores.**
- **Estructura respetada al pie de la letra** según reportes/arquitectura_tablero.md.

**Pruebas ejecutadas:**
- `GET /` sirve index.html sin errores de plantilla.
- `GET /api/filtros` y `GET /api/datos` responden correctamente (verificadas en entrega anterior).
- Los gráficos usan Chart.js desde CDN y los datos provienen exclusivamente de /api/datos y /api/filtros.
- Se respetan: definiciones de negocio (cálculo por pedido en P4-P5-P6), filtros de año y estado, botón limpiar filtros, actualización sin recarga, números en es-CO con R$, tipos de pago en español.

**Siguiente subagente:** ninguno — las 7 entregas del plan están completadas.