"""02_limpiar.py - Entrega 2 (limpiador).

Crea el esquema limpio leyendo solo del esquema crudo. Aplica exactamente 7
decisiones de limpieza sin borrar filas de pedidos ni de items.
Escribe reportes/bitacora.md con el resumen de cada decisión.
"""
import duckdb
import os

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "..", "olist.duckdb")
REPORTES = os.path.join(BASE, "..", "reportes")
os.makedirs(REPORTES, exist_ok=True)

con = duckdb.connect(DB)
con.execute("CREATE SCHEMA IF NOT EXISTS limpio")

bitacora = []
bitacora.append("# Bitácora de limpieza - esquema limpio")
bitacora.append("")
bitacora.append("Base de datos: `olist.duckdb` · esquema origen: `crudo` · esquema destino: `limpio`")
bitacora.append("El esquema crudo no se modifica. No se borran filas de pedidos ni de items.")
bitacora.append("")

def contar(tabla, condicion=None):
    if condicion:
        return con.execute(f"SELECT COUNT(*) FROM limpio.{tabla} WHERE {condicion}").fetchone()[0]
    return con.execute(f"SELECT COUNT(*) FROM limpio.{tabla}").fetchone()[0]

def registrar(tabla, columna, accion, motivo, filas):
    bitacora.append(f"- **{tabla} / {columna}:** {accion}. {motivo}. Filas afectadas: {filas:,}.")

# ------------------------------------------------------------
# 1. limpio.pedidos (nombres en español + tipos)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.pedidos AS
SELECT
    order_id AS id_pedido,
    customer_id AS id_cliente,
    order_status AS estado,
    TRY_CAST(order_purchase_timestamp AS TIMESTAMP) AS fecha_compra,
    TRY_CAST(order_approved_at AS TIMESTAMP) AS fecha_aprobacion,
    TRY_CAST(order_delivered_carrier_date AS TIMESTAMP) AS fecha_despacho,
    TRY_CAST(order_delivered_customer_date AS TIMESTAMP) AS fecha_entrega,
    TRY_CAST(order_estimated_delivery_date AS TIMESTAMP) AS fecha_estimada
FROM crudo.pedidos
""")
n_pedidos = contar("pedidos")
registrar("pedidos", "varias", "Renombrar columnas a español y convertir fechas a TIMESTAMP",
          "Nombres en español y tipos de dato correctos", n_pedidos)

# ------------------------------------------------------------
# 2. limpio.items (nombres en español + tipos)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.items AS
SELECT
    order_id AS id_pedido,
    CAST(order_item_id AS INTEGER) AS numero_item,
    product_id AS id_producto,
    seller_id AS id_vendedor,
    TRY_CAST(shipping_limit_date AS TIMESTAMP) AS fecha_limite_envio,
    CAST(price AS DECIMAL(12,2)) AS precio,
    CAST(freight_value AS DECIMAL(12,2)) AS flete
FROM crudo.items
""")
n_items = contar("items")
registrar("items", "varias", "Renombrar columnas a español y convertir tipos",
          "Nombres en español, número de ítem a entero, precio y flete a DECIMAL(12,2)", n_items)

# ------------------------------------------------------------
# 3. limpio.pagos (nombres en español + tipos)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.pagos_raw AS
SELECT
    order_id AS id_pedido,
    CAST(payment_sequential AS INTEGER) AS numero_pago,
    payment_type AS tipo_pago,
    CAST(payment_installments AS INTEGER) AS n_cuotas,
    CAST(payment_value AS DECIMAL(12,2)) AS valor_pago
FROM crudo.pagos
""")
n_pagos_raw = contar("pagos_raw")
registrar("pagos", "varias", "Renombrar columnas a español y convertir tipos",
          "Nombres en español, tipos enteros y DECIMAL(12,2)", n_pagos_raw)

# ------------------------------------------------------------
# 4. limpio.resenas (nombres en español + tipos)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.resenas_raw AS
SELECT
    review_id AS id_resena,
    order_id AS id_pedido,
    CAST(review_score AS INTEGER) AS calificacion,
    TRY_CAST(review_creation_date AS TIMESTAMP) AS fecha_creacion,
    TRY_CAST(review_answer_timestamp AS TIMESTAMP) AS fecha_respuesta
FROM crudo.resenas
""")
n_resenas_raw = contar("resenas_raw")
registrar("resenas", "varias", "Renombrar columnas a español y convertir tipos",
          "Nombres en español, calificación a entero, fechas a TIMESTAMP", n_resenas_raw)

# ------------------------------------------------------------
# 5. limpio.clientes (nombres en español + tipos + limpieza ciudad/estado)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.clientes AS
SELECT
    customer_id AS id_cliente,
    customer_unique_id AS id_cliente_unico,
    customer_zip_code_prefix AS codigo_postal,
    LOWER(TRIM(customer_city)) AS ciudad,
    UPPER(TRIM(customer_state)) AS estado
FROM crudo.clientes
""")
n_clientes = contar("clientes")
registrar("clientes", "varias", "Renombrar columnas a español y limpiar ciudad/estado",
          "Ciudad en minúscula sin espacios sobrantes, estado en mayúscula", n_clientes)

# ------------------------------------------------------------
# 6. limpio.vendedores (nombres en español + tipos + limpieza ciudad/estado)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.vendedores AS
SELECT
    seller_id AS id_vendedor,
    seller_zip_code_prefix AS codigo_postal,
    LOWER(
        CASE
            WHEN strpos(seller_city, '/') > 0 THEN TRIM(split_part(seller_city, '/', 1))
            WHEN strpos(seller_city, ',') > 0 THEN TRIM(split_part(seller_city, ',', 1))
            WHEN strpos(seller_city, '\\\\') > 0 THEN TRIM(split_part(seller_city, '\\\\', 1))
            ELSE TRIM(seller_city)
        END
    ) AS ciudad,
    UPPER(TRIM(seller_state)) AS estado
FROM crudo.vendedores
""")
n_vendedores = contar("vendedores")
registrar("vendedores", "varias", "Renombrar columnas a español y limpiar ciudad/estado",
          "Ciudad en minúscula sin espacios sobrantes; si tiene barra/coma/barra invertida, se conserva texto antes del signo. Estado en mayúscula", n_vendedores)

# ------------------------------------------------------------
# 7. limpio.productos (sin categoría -> 'sin_categoria' + categoria_ingles)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.productos AS
SELECT
    p.product_id AS id_producto,
    COALESCE(NULLIF(TRIM(p.product_category_name), ''), 'sin_categoria') AS categoria,
    COALESCE(t.product_category_name_english, p.product_category_name) AS categoria_ingles,
    CAST(p.product_name_lenght AS INTEGER) AS largo_nombre,
    CAST(p.product_description_lenght AS INTEGER) AS largo_descripcion,
    CAST(p.product_photos_qty AS INTEGER) AS qty_fotos,
    CAST(p.product_weight_g AS DECIMAL(12,2)) AS peso_g,
    CAST(p.product_length_cm AS DECIMAL(12,2)) AS largo_cm,
    CAST(p.product_height_cm AS DECIMAL(12,2)) AS alto_cm,
    CAST(p.product_width_cm AS DECIMAL(12,2)) AS ancho_cm
FROM crudo.productos p
LEFT JOIN crudo.traduccion t
    ON p.product_category_name = t.product_category_name
""")
n_productos = contar("productos")
n_sin_cat = contar("productos", "categoria = 'sin_categoria'")
registrar("productos", "categoria", "Reemplazar categoría vacía/nula por 'sin_categoria'",
          "Productos sin categoría quedan como 'sin_categoria'", n_sin_cat)
registrar("productos", "categoria_ingles", "Agregar columna con traducción del inglés",
          "Se toma de tabla traduccion; si no hay traducción, se conserva el nombre original", n_productos)

# ------------------------------------------------------------
# 4. limpio.resenas: una fila por pedido (fecha_respuesta más reciente)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.resenas AS
SELECT id_pedido, calificacion, fecha_respuesta
FROM (
    SELECT
        id_pedido,
        calificacion,
        fecha_respuesta,
        ROW_NUMBER() OVER (PARTITION BY id_pedido ORDER BY fecha_respuesta DESC NULLS LAST) AS rn
    FROM limpio.resenas_raw
)
WHERE rn = 1
""")
n_resenas = contar("resenas")
n_pedidos_multi = con.execute(
    "SELECT COUNT(*) FROM (SELECT order_id FROM crudo.resenas GROUP BY order_id HAVING COUNT(*) > 1)"
).fetchone()[0]
registrar("resenas", "varias", "Una sola fila por pedido (fecha_respuesta más reciente)",
          "Pedidos con varias reseñas se reducen a la más reciente; columnas: id_pedido, calificacion, fecha_respuesta", n_pedidos_multi)

# ------------------------------------------------------------
# 5. limpio.pagos: una fila por pedido (agregado)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.pagos AS
SELECT
    id_pedido,
    SUM(valor_pago) AS total_pagado,
    COUNT(*) AS n_pagos,
    ARG_MAX(tipo_pago, valor_pago) AS tipo_pago_principal
FROM limpio.pagos_raw
GROUP BY id_pedido
""")
n_pagos = contar("pagos")
registrar("pagos", "varias", "Una sola fila por pedido con agregación",
          "total_pagado (suma), n_pagos (cantidad) y tipo_pago_principal (tipo del pago de mayor valor)", n_pagos)

# ------------------------------------------------------------
# 7. limpio.pedidos: agregar columna fecha_inconsistente
# ------------------------------------------------------------
con.execute("""
ALTER TABLE limpio.pedidos ADD COLUMN fecha_inconsistente BOOLEAN
""")
con.execute("""
UPDATE limpio.pedidos
SET fecha_inconsistente = TRUE
WHERE (fecha_despacho < fecha_compra)
   OR (fecha_entrega IS NOT NULL AND fecha_despacho IS NOT NULL AND fecha_entrega < fecha_despacho)
""")
con.execute("""
UPDATE limpio.pedidos
SET fecha_inconsistente = FALSE
WHERE fecha_inconsistente IS NULL
""")
n_inc = contar("pedidos", "fecha_inconsistente = TRUE")
registrar("pedidos", "fecha_inconsistente", "Agregar columna booleana para marcar fechas inconsistentes",
          "Verdadero cuando despacho es anterior a compra o entrega es anterior a despacho; se marcan, no se borran", n_inc)

# ------------------------------------------------------------
# limpio.traduccion (copia tal cual)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE limpio.traduccion AS
SELECT * FROM crudo.traduccion
""")
n_trad = contar("traduccion")
registrar("traduccion", "varias", "Copiar tabla de traducción al esquema limpio",
          "Sin cambios; referencia para categoria_ingles", n_trad)

con.close()

# Resumen de filas del esquema limpio
resumen = []
resumen.append("# Filas del esquema limpio")
resumen.append("")
resumen.append("| Tabla | Filas |")
resumen.append("| --- | --- |")
for t in ["pedidos", "items", "pagos", "resenas", "clientes", "productos", "vendedores", "traduccion"]:
    con2 = duckdb.connect(DB, read_only=True)
    n = con2.execute(f"SELECT COUNT(*) FROM limpio.{t}").fetchone()[0]
    con2.close()
    resumen.append(f"| `{t}` | {n:,} |")
resumen.append("")

bitacora_path = os.path.join(REPORTES, "bitacora.md")
with open(bitacora_path, "w", encoding="utf-8") as f:
    f.write("\n".join(bitacora))

print(f"Bitácora escrita en: {bitacora_path}")
print("\n".join(resumen))
