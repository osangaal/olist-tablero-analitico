"""01_perfilar.py - Entrega 1 (perfilador).

Crea (o reemplaza) olist.duckdb con los esquemas crudo, limpio y estrella,
y carga los 8 CSV de Insumos al esquema crudo con todas las columnas como texto.
Nombres de tabla en español: pedidos, items, pagos, resenas, clientes,
productos, vendedores, traduccion.

Escribe reportes/inventario.md con:
 a) Tabla de cada tabla cruda: filas y columnas.
 b) Hallazgos con cifras exactas.
"""
import duckdb
import os

BASE = os.path.dirname(os.path.abspath(__file__))
INSUMOS = os.path.join(BASE, "..", "Insumos")
DB = os.path.join(BASE, "..", "olist.duckdb")
REPORTES = os.path.join(BASE, "..", "reportes")
os.makedirs(REPORTES, exist_ok=True)

# archivo CSV -> nombre de tabla en español
ARCHIVOS = [
    ("olist_orders_dataset.csv", "pedidos"),
    ("olist_order_items_dataset.csv", "items"),
    ("olist_order_payments_dataset.csv", "pagos"),
    ("olist_order_reviews_dataset.csv", "resenas"),
    ("olist_customers_dataset.csv", "clientes"),
    ("olist_products_dataset.csv", "productos"),
    ("olist_sellers_dataset.csv", "vendedores"),
    ("product_category_name_translation.csv", "traduccion"),
]

con = duckdb.connect(DB)
con.execute("CREATE SCHEMA IF NOT EXISTS crudo")
con.execute("CREATE SCHEMA IF NOT EXISTS limpio")
con.execute("CREATE SCHEMA IF NOT EXISTS estrella")

for archivo, tabla in ARCHIVOS:
    ruta = os.path.join(INSUMOS, archivo).replace("\\", "/")
    con.execute(
        f"CREATE OR REPLACE TABLE crudo.{tabla} AS "
        f"SELECT * FROM read_csv_auto('{ruta}', all_varchar=true)"
    )

lineas = []
lineas.append("# Inventario de calidad - esquema crudo")
lineas.append("")
lineas.append("Base de datos: `olist.duckdb` · esquema: `crudo`")
lineas.append("Todas las columnas cargadas como texto (`all_varchar`).")
lineas.append("")
lineas.append("## a) Tablas crudas: filas y columnas")
lineas.append("")
lineas.append("| Tabla | Archivo | Filas | Columnas |")
lineas.append("| --- | --- | --- | --- |")

filas_por_tabla = {}
columnas_por_tabla = {}
for archivo, tabla in ARCHIVOS:
    n_filas = con.execute(f"SELECT COUNT(*) FROM crudo.{tabla}").fetchone()[0]
    n_cols = len(con.execute(f"DESCRIBE crudo.{tabla}").fetchall())
    filas_por_tabla[tabla] = n_filas
    columnas_por_tabla[tabla] = n_cols
    lineas.append(f"| `{tabla}` | `{archivo}` | {n_filas:,} | {n_cols} |")

lineas.append("")
lineas.append("## b) Hallazgos (cifras exactas)")
lineas.append("")

# b1 - productos sin categoría
n_sin_cat = con.execute(
    "SELECT COUNT(*) FROM crudo.productos WHERE product_category_name IS NULL OR product_category_name = ''"
).fetchone()[0]
lineas.append(f"- **Productos sin categoría:** {n_sin_cat:,}")

# b2 - review_id repetidos en resenas
n_review_rep = con.execute(
    "SELECT COUNT(*) FROM (SELECT review_id FROM crudo.resenas GROUP BY review_id HAVING COUNT(*) > 1)"
).fetchone()[0]
lineas.append(f"- **Valores de review_id repetidos en resenas:** {n_review_rep:,}")

# pedidos con más de una reseña
n_pedidos_multi_resena = con.execute(
    "SELECT COUNT(*) FROM (SELECT order_id FROM crudo.resenas GROUP BY order_id HAVING COUNT(*) > 1)"
).fetchone()[0]
lineas.append(f"- **Pedidos con más de una reseña:** {n_pedidos_multi_resena:,}")

# b3 - pedidos sin items
n_sin_items = con.execute(
    "SELECT COUNT(*) FROM crudo.pedidos p WHERE NOT EXISTS (SELECT 1 FROM crudo.items i WHERE i.order_id = p.order_id)"
).fetchone()[0]
lineas.append(f"- **Pedidos sin ningún producto en items:** {n_sin_items:,}")

# b4 - pedidos sin pago
n_sin_pago = con.execute(
    "SELECT COUNT(*) FROM crudo.pedidos p WHERE NOT EXISTS (SELECT 1 FROM crudo.pagos pa WHERE pa.order_id = p.order_id)"
).fetchone()[0]
lineas.append(f"- **Pedidos sin ningún pago:** {n_sin_pago:,}")

# b5 - categorías sin traducción
n_cat_sin_trad = con.execute(
    "SELECT COUNT(DISTINCT p.product_category_name) FROM crudo.productos p "
    "LEFT JOIN crudo.traduccion t ON p.product_category_name = t.product_category_name "
    "WHERE t.product_category_name IS NULL AND p.product_category_name IS NOT NULL AND p.product_category_name <> ''"
).fetchone()[0]
lineas.append(f"- **Categorías de producto que no aparecen en traduccion:** {n_cat_sin_trad:,}")

# b6 - fechas inconsistentes (despacho antes de compra, o entrega antes de despacho)
n_fechas_inc = con.execute(
    "SELECT COUNT(*) FROM crudo.pedidos "
    "WHERE (TRY_CAST(order_delivered_carrier_date AS TIMESTAMP) < TRY_CAST(order_purchase_timestamp AS TIMESTAMP)) "
    "   OR (TRY_CAST(order_delivered_customer_date AS TIMESTAMP) < TRY_CAST(order_delivered_carrier_date AS TIMESTAMP))"
).fetchone()[0]
lineas.append(f"- **Pedidos con fecha de despacho anterior a la compra, o entrega anterior al despacho:** {n_fechas_inc:,}")

# b7 - 10 ejemplos de ciudades de vendedores mal escritas
lineas.append("- **Ejemplos de ciudades de vendedores mal escritas (con barra, coma o números):**")
ciudades = con.execute(
    "SELECT DISTINCT seller_city FROM crudo.vendedores "
    "WHERE seller_city LIKE '%/%' OR seller_city LIKE '%,%' OR seller_city ~ '[0-9]' "
    "ORDER BY seller_city LIMIT 10"
).fetchall()
for (c,) in ciudades:
    lineas.append(f"  - `{c}`")

# b8 - clientes únicos vs customer_id
n_clientes_unicos = con.execute(
    "SELECT COUNT(DISTINCT customer_unique_id) FROM crudo.clientes"
).fetchone()[0]
n_customer_id = con.execute(
    "SELECT COUNT(DISTINCT customer_id) FROM crudo.clientes"
).fetchone()[0]
lineas.append(f"- **Clientes únicos (customer_unique_id):** {n_clientes_unicos:,}")
lineas.append(f"- **customer_id distintos:** {n_customer_id:,}")

lineas.append("")

inventario = os.path.join(REPORTES, "inventario.md")
with open(inventario, "w", encoding="utf-8") as f:
    f.write("\n".join(lineas))

con.close()

print(f"Inventario escrito en: {inventario}")
print(f"Tablas cargadas en crudo: {len(ARCHIVOS)}")
print(f"Esquemas creados: crudo, limpio, estrella")
