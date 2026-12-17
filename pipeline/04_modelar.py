"""04_modelar.py - Entrega 4 (modelador).

Crea el esquema estrella leyendo solo del esquema limpio.
Tablas: dim_cliente, dim_producto, dim_vendedor, dim_fecha, dim_pedido, hechos_ventas.
Escribe reportes/resumen_estrella.md y verifica consistencia.
"""
import duckdb
import os

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "..", "olist.duckdb")
REPORTES = os.path.join(BASE, "..", "reportes")
os.makedirs(REPORTES, exist_ok=True)

con = duckdb.connect(DB)
con.execute("CREATE SCHEMA IF NOT EXISTS estrella")

# ------------------------------------------------------------
# estrella.dim_cliente
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_cliente AS
SELECT id_cliente, id_cliente_unico, ciudad, estado
FROM limpio.clientes
""")

# ------------------------------------------------------------
# estrella.dim_producto
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_producto AS
SELECT id_producto, categoria, categoria_ingles, peso_g
FROM limpio.productos
""")

# ------------------------------------------------------------
# estrella.dim_vendedor
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_vendedor AS
SELECT id_vendedor, ciudad, estado
FROM limpio.vendedores
""")

# ------------------------------------------------------------
# estrella.dim_fecha (calendario entre primera y última fecha_compra)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_fecha AS
SELECT
    CAST(d AS DATE) AS fecha,
    CAST(EXTRACT(year FROM d) AS INTEGER) AS anio,
    CAST(EXTRACT(quarter FROM d) AS INTEGER) AS trimestre,
    CAST(EXTRACT(month FROM d) AS INTEGER) AS mes,
    CAST(EXTRACT(day FROM d) AS INTEGER) AS dia,
    CAST(EXTRACT(dow FROM d) AS INTEGER) AS dia_semana
FROM generate_series(
    (SELECT MIN(fecha_compra)::DATE FROM limpio.pedidos),
    (SELECT MAX(fecha_compra)::DATE FROM limpio.pedidos),
    INTERVAL 1 DAY
) AS t(d)
""")

# ------------------------------------------------------------
# estrella.dim_pedido
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE estrella.dim_pedido AS
SELECT
    p.id_pedido,
    p.estado,
    COALESCE(pa.tipo_pago_principal, '') AS tipo_pago_principal,
    COALESCE(pa.total_pagado, 0) AS total_pagado,
    COALESCE(pa.n_pagos, 0) AS n_pagos,
    r.calificacion,
    CASE
        WHEN p.fecha_entrega IS NOT NULL AND p.fecha_compra IS NOT NULL
        THEN DATE_DIFF('day', p.fecha_compra, p.fecha_entrega)
    END AS dias_entrega,
    CASE
        WHEN p.fecha_entrega IS NOT NULL AND p.fecha_estimada IS NOT NULL
        THEN p.fecha_entrega > p.fecha_estimada
    END AS entrega_tardia,
    p.fecha_inconsistente
FROM limpio.pedidos p
LEFT JOIN limpio.pagos pa ON pa.id_pedido = p.id_pedido
LEFT JOIN limpio.resenas r ON r.id_pedido = p.id_pedido
""")

# ------------------------------------------------------------
# estrella.hechos_ventas (grano: un producto dentro de un pedido)
# ------------------------------------------------------------
con.execute("""
CREATE OR REPLACE TABLE estrella.hechos_ventas AS
SELECT
    i.id_pedido,
    i.numero_item,
    p.id_cliente,
    i.id_producto,
    i.id_vendedor,
    CAST(p.fecha_compra AS DATE) AS fecha_compra,
    i.precio,
    i.flete,
    (i.precio + i.flete) AS total
FROM limpio.items i
JOIN limpio.pedidos p ON p.id_pedido = i.id_pedido
""")

con.close()

# ------------------------------------------------------------
# Verificaciones
# ------------------------------------------------------------
con2 = duckdb.connect(DB, read_only=True)

def filas(tabla):
    return con2.execute(f"SELECT COUNT(*) FROM estrella.{tabla}").fetchone()[0]

filas_items_limpio = con2.execute("SELECT COUNT(*) FROM limpio.items").fetchone()[0]
filas_hechos = filas("hechos_ventas")
suma_precio_items = con2.execute("SELECT COALESCE(SUM(precio),0) FROM limpio.items").fetchone()[0]
suma_precio_hechos = con2.execute("SELECT COALESCE(SUM(precio),0) FROM estrella.hechos_ventas").fetchone()[0]

# Huérfanos
hu_cliente = con2.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas hv
    LEFT JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
    WHERE dc.id_cliente IS NULL
""").fetchone()[0]
hu_producto = con2.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas hv
    LEFT JOIN estrella.dim_producto dp ON dp.id_producto = hv.id_producto
    WHERE dp.id_producto IS NULL
""").fetchone()[0]
hu_vendedor = con2.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas hv
    LEFT JOIN estrella.dim_vendedor dv ON dv.id_vendedor = hv.id_vendedor
    WHERE dv.id_vendedor IS NULL
""").fetchone()[0]
hu_fecha = con2.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas hv
    LEFT JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
    WHERE df.fecha IS NULL
""").fetchone()[0]
hu_pedido = con2.execute("""
    SELECT COUNT(*) FROM estrella.hechos_ventas hv
    LEFT JOIN estrella.dim_pedido dp2 ON dp2.id_pedido = hv.id_pedido
    WHERE dp2.id_pedido IS NULL
""").fetchone()[0]

# Reporte
lineas = []
lineas.append("# Resumen del modelo estrella")
lineas.append("")
lineas.append("Base de datos: `olist.duckdb` · esquema: `estrella` (solo lectura de `limpio`)")
lineas.append("")
lineas.append("## a) Filas de cada tabla del esquema estrella")
lineas.append("")
lineas.append("| Tabla | Filas |")
lineas.append("| --- | --- |")
for t in ["dim_cliente", "dim_producto", "dim_vendedor", "dim_fecha", "dim_pedido", "hechos_ventas"]:
    lineas.append(f"| `{t}` | {filas(t):,} |")
lineas.append("")
lineas.append("## b) Consistencia con limpio.items")
lineas.append("")
lineas.append(f"- Filas en limpio.items: {filas_items_limpio:,}")
lineas.append(f"- Filas en estrella.hechos_ventas: {filas_hechos:,}")
lineas.append(f"- Suma de precio en limpio.items: {float(suma_precio_items):,.2f}")
lineas.append(f"- Suma de precio en estrella.hechos_ventas: {float(suma_precio_hechos):,.2f}")
lineas.append(f"- Filas coinciden: {'SÍ' if filas_items_limpio == filas_hechos else 'NO'}")
lineas.append(f"- Suma de precio coincide: {'SÍ' if abs(float(suma_precio_items) - float(suma_precio_hechos)) < 0.01 else 'NO'}")
lineas.append("")
lineas.append("## c) Filas huérfanas en hechos_ventas")
lineas.append("")
lineas.append("| Dimensión | Filas huérfanas |")
lineas.append("| --- | --- |")
lineas.append(f"| cliente | {hu_cliente:,} |")
lineas.append(f"| producto | {hu_producto:,} |")
lineas.append(f"| vendedor | {hu_vendedor:,} |")
lineas.append(f"| fecha | {hu_fecha:,} |")
lineas.append(f"| pedido | {hu_pedido:,} |")
lineas.append("")
lineas.append("## Veredicto")
ok = (filas_items_limpio == filas_hechos and
      abs(float(suma_precio_items) - float(suma_precio_hechos)) < 0.01 and
      hu_cliente == 0 and hu_producto == 0 and hu_vendedor == 0 and hu_fecha == 0 and hu_pedido == 0)
lineas.append(f"- Modelo estrella consistente: {'SÍ' if ok else 'NO'}")
lineas.append("")

reporte_path = os.path.join(REPORTES, "resumen_estrella.md")
with open(reporte_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lineas))

print(f"Reporte escrito en: {reporte_path}")
print("")
print("| Tabla | Filas |")
print("| --- | --- |")
for t in ["dim_cliente", "dim_producto", "dim_vendedor", "dim_fecha", "dim_pedido", "hechos_ventas"]:
    print(f"| `{t}` | {filas(t):,} |")
print("")
print(f"hechos_ventas filas: {filas_hechos:,} (limpio.items: {filas_items_limpio:,}) -> coinciden: {filas_items_limpio == filas_hechos}")
print(f"hechos_ventas suma precio: {float(suma_precio_hechos):,.2f} (limpio.items: {float(suma_precio_items):,.2f}) -> coincide: {abs(float(suma_precio_items) - float(suma_precio_hechos)) < 0.01}")
print(f"Huérfanos -> cliente: {hu_cliente}, producto: {hu_producto}, vendedor: {hu_vendedor}, fecha: {hu_fecha}, pedido: {hu_pedido}")
print(f"Modelo consistente: {ok}")

con2.close()
