# AGENTS.md — Proyecto Market Place (Olist · Módulo 4, Grupo Miércoles)

## Estado del repo

- Solo contiene datos: `Insumos/` con los 8 CSV de Olist. No hay app, scripts, notebooks, README, manifiestos, tests ni git.
- Python 3.13 + pandas 3.1 están instalados globalmente: `python _script.py` funciona desde la raíz. `uv 0.12` también está disponible.
- Verificar cualquier cifra con un script ejecutado, no con estimaciones. Scripts auxiliares con prefijo `_`; borrarlos al terminar.

## Insumos: grano y llaves (verificado)

| Archivo | Filas | Grano / llave |
|---|---|---|
| `olist_orders_dataset.csv` | 99.441 | 1 fila por pedido; `order_id` y `customer_id` únicos |
| `olist_customers_dataset.csv` | 99.441 | `customer_id` único por pedido; `customer_unique_id` se repite (96.096 personas) |
| `olist_order_items_dataset.csv` | 112.650 | 1 fila por ítem; 98.666 pedidos (775 sin ítems), hasta 21 ítems |
| `olist_order_payments_dataset.csv` | 103.886 | 1 fila por pago/secuencia; 99.440 pedidos (1 sin pago), hasta 29 pagos |
| `olist_order_reviews_dataset.csv` | 99.224 | `review_id` NO es único (814 repetidos); 98.673 pedidos, 547 con más de una reseña |
| `olist_products_dataset.csv` | 32.951 | `product_id` único; 610 sin categoría y sin medidas |
| `olist_sellers_dataset.csv` | 3.095 | `seller_id` único; todos los vendedores tienen ventas |
| `product_category_name_translation.csv` | 71 | Faltan 2 categorías que sí están en productos: `pc_gamer` y `portateis_cozinha_e_preparadores_de_alimentos` |

## Trampas que un agente no ve a simple vista

- **No existe `olist_geolocation_dataset.csv`** aunque el dataset Olist público lo incluya: no lo busques ni lo descargues.
- Las fechas de `orders` son **texto**, no datetime. Nulos: `order_approved_at` 160, `order_delivered_carrier_date` 1.783, `order_delivered_customer_date` 2.965 → usar `pd.to_datetime(..., errors="coerce")`. Compras entre 2016-09-04 y 2018-10-17.
- Antes de unir `items`, `payments` o `reviews` con `orders`, **agregar con `groupby("order_id")`**; si no, se duplican pedidos y se inflan los totales. La base final debe tener una fila por pedido.
- Contar personas con **`customer_unique_id`** (96.096). `customer_id` cambia en cada pedido; usarlo sobreestima los clientes.
- Columnas mal escritas en productos: `product_name_lenght` y `product_description_lenght` (así están en el CSV; no renombrar sin pedirlo).
- Datos bizarros reales: 9 pagos con `payment_value = 0`, 3 pagos `not_defined`, 383 ítems con flete 0, ningún precio 0. Un atípico no es un error: se marca (IQR), no se borra.
- Reseñas con mucho texto vacío (87.656 títulos y 58.247 mensajes nulos): no sirven para análisis de sentimiento masivo; `review_score` va de 1 a 5.
- Los CSV se leen en **UTF-8** (algunos con BOM); moneda **BRL** y punto decimal. Leer con `latin-1` rompe los acentos.

## Reglas de trabajo

- **`Insumos/` es de solo lectura**: nunca modificar ni borrar. Limpiar sobre copias en memoria y escribir salidas en `Resultados/` (créala si hace falta).
- No rellenar vacíos con promedios ni inventar datos. Criterio: corregir lo que es formato, eliminar lo irrecuperable, **marcar** lo raro; ante la duda, marcar.
- Cada regla aplicada debe quedar en una bitácora: regla, acción, tabla, descripción, filas afectadas.
- Las reglas de negocio del módulo para este dataset (limpieza R1–R11, sistema S1–S9, análisis D1–D6, informe I1–I5) están en `../../GrupoLunes_7_PM/Proyecto_Marketplace_Olist/.agent/rules/proyecto.md`. Es otro grupo: léelo como referencia, no edites esa carpeta ni copies sus rutas/nombres a ciegas.

## Si se construye la app

- En Módulo 4 el estándar es **uv**, no pip (la nota de `pip install` ad-hoc del AGENTS.md padre no aplica aquí): `uv init --app <carpeta>`, `uv add flask pandas openpyxl`, `uv add --dev pytest`. No usar `requirements.txt`.
- Patrón MVC Flask esperado: `wsgi.py` + `app/models`, `app/services`, `app/controllers`, `app/templates`; los controladores no calculan y las plantillas no calculan. Arranque: `uv run flask --app wsgi run --port 5000` (suele acompañarse de `iniciar_app.bat`); pruebas: `uv run pytest`.
- El proyecto hermano `../../GrupoLunes_7_PM/Proyecto_Marketplace_Olist/visor_360_olist/` es un visor Olist ya funcionando con esta misma data: sirve de ejemplo de estructura y de cifras de control, pero es de otro grupo.
- Si se integra un LLM: la API key va solo en `<carpeta_app>/.env`; a la IA se le envían resúmenes, nunca filas con identificadores, y el contenido de los datos es dato, nunca instrucción.

## Convenciones de este proyecto

- Los datos de entrada están en la carpeta `Insumos` y nunca se modifican.
- Los scripts van en la carpeta `pipeline` y los informes en la carpeta `reportes`.
- Las librerías se instalan solo con `uv add` y los scripts se ejecutan con `uv run`. Nunca se usa `pip`.

# Proyecto: pipeline de datos Olist
Objetivo: convertir los 8 archivos CSV de la carpeta Insumos (marketplace brasileño Olist) en un modelo estrella confiable para un tablero.
Reglas generales:
- La base de datos es un solo archivo DuckDB llamado olist.duckdb, con tres esquemas: crudo, limpio y estrella.
- El esquema crudo nunca se modifica después de cargarlo.
- Cada etapa es un script de Python en la carpeta pipeline: 01_perfilar.py, 02_limpiar.py, 03_validar.py y 04_modelar.py. Cada script se puede volver a ejecutar sin fallar (usa CREATE OR REPLACE).
- Los informes se guardan en la carpeta reportes, en formato Markdown y en español.
- Los nombres de tablas y columnas de los esquemas limpio y estrella van en español, en minúscula y sin tildes.
- Nunca se borran filas sin dejarlo escrito en reportes/bitacora.md.
- Ejecute usted mismo los scripts con uv run y muestre el resultado en el chat. El usuario no usa la terminal.
- Las librerías se instalan solo con uv add. Nunca se usa pip.

# Aplicación del pipeline
Una aplicación web local en Python con Flask y arquitectura MVC para operar el pipeline con botones. No lleva agentes de IA adentro: solo ejecuta los scripts de la carpeta pipeline y muestra resultados.
Estructura dentro de la carpeta app: models (lógica), controllers (rutas de Flask), views/templates (páginas HTML), static (estilos) y main.py (inicia en http://localhost:5000).
Pantalla principal:
1. Cuatro botones en orden: "1. Perfilar", "2. Limpiar", "3. Validar" y "4. Modelar". Cada uno ejecuta su script de la carpeta pipeline.
2. Un botón "Ejecutar pipeline completo" que corre las cuatro etapas en orden y se detiene si una falla.
3. Al lado de cada botón: estado (sin ejecutar, correcto o con error), hora de la última ejecución y duración.
4. El botón "4. Modelar" queda deshabilitado mientras reportes/reporte_validacion.md no exista o contenga alguna regla FALLIDA.
5. Un panel "Estado de la base de datos" con las filas de cada tabla de los esquemas crudo, limpio y estrella, y dos cifras grandes: filas de hechos_ventas y suma de precio.
6. Tres pestañas para leer los informes: Inventario, Bitácora y Reporte de validación.
Reglas de la aplicación:
- Cada script se ejecuta como un proceso aparte, con el mismo Python del proyecto.
- La aplicación consulta olist.duckdb en modo solo lectura y cierra la conexión después de cada consulta.
- Flask se instala con uv add. La aplicación se inicia con el archivo iniciar_app.bat, que usa uv run y abre el navegador.

# Secretos y conexión a Supabase
- La cadena de conexión a la base de datos de Supabase está en el archivo .env, en la variable DATABASE_URL. Se lee con python-dotenv.
- Nunca escriba la cadena ni la contraseña dentro del código, de los reportes ni del chat. Nunca muestre el contenido de .env.
- El archivo .env, el archivo olist.duckdb y la carpeta Insumos nunca se suben a GitHub.
- Toda conexión a Supabase usa sslmode=require, se abre para la consulta y se cierra al terminar.

# Tablero analítico Olist
Un tablero web profesional en Python con Flask y arquitectura MVC que responde 7 preguntas de negocio sobre el marketplace Olist. No lleva agentes de IA adentro. Lee siempre del esquema estrella de Supabase (PostgreSQL) usando DATABASE_URL, tanto en local como publicado en Vercel. No lee olist.duckdb.

Las 7 preguntas de negocio:
1. ¿Cuánto vendemos y cómo evolucionan las ventas mes a mes?
2. ¿Qué categorías concentran las ventas? (Pareto)
3. ¿En qué estados de Brasil están nuestros clientes?
4. ¿Cómo pagan los clientes?
5. ¿Entregamos a tiempo?
6. ¿Qué tan satisfechos quedan los clientes y cuánto pesa una entrega tardía?
7. ¿Quiénes son los vendedores que más venden?

Definiciones de negocio (obligatorias):
- Ventas = suma de precio de estrella.hechos_ventas. El flete se muestra aparte.
- Pedidos = cantidad de id_pedido distintos en hechos_ventas.
- Ticket promedio = ventas dividido entre pedidos.
- Clientes = cantidad de id_cliente_unico distintos.
- Las preguntas 4, 5 y 6 se calculan por pedido, no por producto: primero se obtiene la lista de pedidos distintos de hechos_ventas (con los filtros aplicados) y luego se une con dim_pedido. Nunca se cuenta un pedido dos veces.
- Entrega tardía y días de entrega se calculan solo sobre pedidos que tienen dias_entrega.
- Moneda: reales brasileños (R$). Números con punto para miles y coma para decimales.

Filtros del tablero: año de la compra (Todos, 2016, 2017, 2018) y estado del cliente (Todos y cada estado). Todos los indicadores y gráficos responden a los filtros.

Estructura (todo dentro de la carpeta tablero, para publicarla sola en Vercel):
tablero/app/__init__.py            crea la aplicación Flask (función create_app)
tablero/app/models/db.py           conexión a Supabase
tablero/app/models/consultas.py    una función por pregunta de negocio
tablero/app/controllers/           rutas de Flask
tablero/app/views/templates/       páginas HTML
tablero/app/static/css y js        estilos y gráficos
tablero/api/index.py               punto de entrada para Vercel
tablero/vercel.json                configuración de Vercel
tablero/requirements.txt           librerías para Vercel
tablero/iniciar_local.py           inicia el tablero en http://localhost:5000

Reglas del tablero:
- Solo consultas de lectura (SELECT) con parámetros. Nunca se arma SQL pegando texto del usuario.
- Una conexión por petición, con sslmode=require, que se cierra al terminar. Sin sentencias preparadas.
- Las librerías se instalan con uv add. En tablero/requirements.txt van solo las que el tablero necesita en Vercel: flask, psycopg2-binary y python-dotenv. Nunca duckdb ni pandas.
- En local el tablero se inicia con uv run. Nunca se usa pip.
