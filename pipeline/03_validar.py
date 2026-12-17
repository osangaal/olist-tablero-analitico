"""03_validar.py - Entrega 3 (validador).

Comprueba 8 reglas de negocio sobre el esquema limpio sin modificar nada.
Escribe reportes/reporte_validacion.md con cada regla marcada APROBADA o FALLIDA
y su cifra demostrativa.
"""
import duckdb
import os

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "..", "olist.duckdb")
REPORTES = os.path.join(BASE, "..", "reportes")
os.makedirs(REPORTES, exist_ok=True)

con = duckdb.connect(DB, read_only=True)

resultados = []

def verificar(nombre, sql_ok, cifra_ok, cifra_real, detalle=""):
    """Devuelve (estado, cifra) donde estado es APROBADA o FALLIDA."""
    fila = con.execute(sql_ok).fetchone()
    ok = fila[0] if fila else 0
    estado = "APROBADA" if ok == cifra_ok else "FALLIDA"
    resultados.append({
        "regla": nombre,
        "estado": estado,
        "cifra_ok": cifra_ok,
        "cifra_real": cifra_real,
        "detalle": detalle,
    })

# ------------------------------------------------------------
# Regla 1: limpio.pedidos tiene las mismas filas que crudo.pedidos y id_pedido no se repite.
# ------------------------------------------------------------
filas_crudo_pedidos = con.execute("SELECT COUNT(*) FROM crudo.pedidos").fetchone()[0]
filas_limpio_pedidos = con.execute("SELECT COUNT(*) FROM limpio.pedidos").fetchone()[0]
id_pedido_repite = con.execute(
    "SELECT COUNT(*) FROM (SELECT id_pedido FROM limpio.pedidos GROUP BY id_pedido HAVING COUNT(*) > 1)"
).fetchone()[0]
ok1 = (filas_limpio_pedidos == filas_crudo_pedidos) and (id_pedido_repite == 0)
resultados.append({
    "regla": "1. limpio.pedidos tiene las mismas filas que crudo.pedidos y id_pedido no se repite",
    "estado": "APROBADA" if ok1 else "FALLIDA",
    "cifra": f"{filas_limpio_pedidos:,} filas (crudo: {filas_crudo_pedidos:,}); id_pedido repetidos: {id_pedido_repite:,}",
})

# ------------------------------------------------------------
# Regla 2: limpio.items tiene las mismas filas que crudo.items.
# ------------------------------------------------------------
filas_crudo_items = con.execute("SELECT COUNT(*) FROM crudo.items").fetchone()[0]
filas_limpio_items = con.execute("SELECT COUNT(*) FROM limpio.items").fetchone()[0]
ok2 = filas_limpio_items == filas_crudo_items
resultados.append({
    "regla": "2. limpio.items tiene las mismas filas que crudo.items",
    "estado": "APROBADA" if ok2 else "FALLIDA",
    "cifra": f"{filas_limpio_items:,} filas (crudo: {filas_crudo_items:,})",
})

# ------------------------------------------------------------
# Regla 3: suma de precio y suma de flete en limpio.items = crudo.items.
# ------------------------------------------------------------
suma_precio_crudo = con.execute("SELECT CAST(COALESCE(SUM(CAST(price AS DOUBLE)),0) AS DOUBLE) FROM crudo.items").fetchone()[0]
suma_flete_crudo = con.execute("SELECT CAST(COALESCE(SUM(CAST(freight_value AS DOUBLE)),0) AS DOUBLE) FROM crudo.items").fetchone()[0]
suma_precio_limpio = con.execute("SELECT COALESCE(SUM(precio),0) FROM limpio.items").fetchone()[0]
suma_flete_limpio = con.execute("SELECT COALESCE(SUM(flete),0) FROM limpio.items").fetchone()[0]
ok3 = (abs(float(suma_precio_limpio) - float(suma_precio_crudo)) < 0.01) and (abs(float(suma_flete_limpio) - float(suma_flete_crudo)) < 0.01)
resultados.append({
    "regla": "3. La suma de precio y la suma de flete en limpio.items son iguales a las de crudo.items",
    "estado": "APROBADA" if ok3 else "FALLIDA",
    "cifra": f"precio limpio: {suma_precio_limpio:,.2f} (crudo: {suma_precio_crudo:,.2f}); flete limpio: {suma_flete_limpio:,.2f} (crudo: {suma_flete_crudo:,.2f})",
})

# ------------------------------------------------------------
# Regla 4: suma de total_pagado en limpio.pagos = suma de payment_value en crudo.pagos.
# ------------------------------------------------------------
suma_total_pagado = con.execute("SELECT COALESCE(SUM(total_pagado),0) FROM limpio.pagos").fetchone()[0]
suma_payment_value_crudo = con.execute("SELECT CAST(COALESCE(SUM(CAST(payment_value AS DOUBLE)),0) AS DOUBLE) FROM crudo.pagos").fetchone()[0]
ok4 = abs(float(suma_total_pagado) - float(suma_payment_value_crudo)) < 0.01
resultados.append({
    "regla": "4. La suma de total_pagado en limpio.pagos es igual a la suma de payment_value en crudo.pagos",
    "estado": "APROBADA" if ok4 else "FALLIDA",
    "cifra": f"total_pagado limpio: {suma_total_pagado:,.2f}; payment_value crudo: {suma_payment_value_crudo:,.2f}",
})

# ------------------------------------------------------------
# Regla 5: En limpio.resenas y en limpio.pagos, id_pedido no se repite.
# ------------------------------------------------------------
resenas_repite = con.execute(
    "SELECT COUNT(*) FROM (SELECT id_pedido FROM limpio.resenas GROUP BY id_pedido HAVING COUNT(*) > 1)"
).fetchone()[0]
pagos_repite = con.execute(
    "SELECT COUNT(*) FROM (SELECT id_pedido FROM limpio.pagos GROUP BY id_pedido HAVING COUNT(*) > 1)"
).fetchone()[0]
ok5 = (resenas_repite == 0) and (pagos_repite == 0)
resultados.append({
    "regla": "5. En limpio.resenas y en limpio.pagos, id_pedido no se repite",
    "estado": "APROBADA" if ok5 else "FALLIDA",
    "cifra": f"id_pedido repetidos en resenas: {resenas_repite:,}; en pagos: {pagos_repite:,}",
})

# ------------------------------------------------------------
# Regla 6: calificaciones entre 1 y 5, y no hay precios ni fletes negativos.
# ------------------------------------------------------------
cal_fuera = con.execute("SELECT COUNT(*) FROM limpio.resenas WHERE calificacion < 1 OR calificacion > 5").fetchone()[0]
precio_neg = con.execute("SELECT COUNT(*) FROM limpio.items WHERE precio < 0").fetchone()[0]
flete_neg = con.execute("SELECT COUNT(*) FROM limpio.items WHERE flete < 0").fetchone()[0]
ok6 = (cal_fuera == 0) and (precio_neg == 0) and (flete_neg == 0)
resultados.append({
    "regla": "6. Todas las calificaciones están entre 1 y 5, y no hay precios ni fletes negativos",
    "estado": "APROBADA" if ok6 else "FALLIDA",
    "cifra": f"calificaciones fuera de rango: {cal_fuera:,}; precios negativos: {precio_neg:,}; fletes negativos: {flete_neg:,}",
})

# ------------------------------------------------------------
# Regla 7: Ningún pedido tiene fecha_entrega anterior a fecha_compra.
# ------------------------------------------------------------
entrega_temprana = con.execute(
    "SELECT COUNT(*) FROM limpio.pedidos WHERE fecha_entrega IS NOT NULL AND fecha_compra IS NOT NULL AND fecha_entrega < fecha_compra"
).fetchone()[0]
ok7 = entrega_temprana == 0
resultados.append({
    "regla": "7. Ningún pedido tiene fecha_entrega anterior a fecha_compra",
    "estado": "APROBADA" if ok7 else "FALLIDA",
    "cifra": f"pedidos con entrega anterior a compra: {entrega_temprana:,}",
})

# ------------------------------------------------------------
# Regla 8: Todo item encuentra su pedido, producto y vendedor.
# ------------------------------------------------------------
item_sin_pedido = con.execute(
    "SELECT COUNT(*) FROM limpio.items i WHERE NOT EXISTS (SELECT 1 FROM limpio.pedidos p WHERE p.id_pedido = i.id_pedido)"
).fetchone()[0]
item_sin_producto = con.execute(
    "SELECT COUNT(*) FROM limpio.items i WHERE NOT EXISTS (SELECT 1 FROM limpio.productos pr WHERE pr.id_producto = i.id_producto)"
).fetchone()[0]
item_sin_vendedor = con.execute(
    "SELECT COUNT(*) FROM limpio.items i WHERE NOT EXISTS (SELECT 1 FROM limpio.vendedores v WHERE v.id_vendedor = i.id_vendedor)"
).fetchone()[0]
ok8 = (item_sin_pedido == 0) and (item_sin_producto == 0) and (item_sin_vendedor == 0)
resultados.append({
    "regla": "8. Todo item encuentra su pedido en limpio.pedidos, su producto en limpio.productos y su vendedor en limpio.vendedores",
    "estado": "APROBADA" if ok8 else "FALLIDA",
    "cifra": f"items sin pedido: {item_sin_pedido:,}; sin producto: {item_sin_producto:,}; sin vendedor: {item_sin_vendedor:,}",
})

con.close()

# Escribir reporte
lineas = []
lineas.append("# Reporte de validación - esquema limpio")
lineas.append("")
lineas.append("Base de datos: `olist.duckdb` · esquema: `limpio` (solo lectura, sin modificaciones)")
lineas.append("")
lineas.append("Cada regla termina en APROBADA o FALLIDA, con la cifra que lo demuestra.")
lineas.append("")
lineas.append("## Resultado de las 8 reglas")
lineas.append("")
lineas.append("| Regla | Resultado | Cifra |")
lineas.append("| --- | --- | --- |")
for r in resultados:
    emoji = "✅" if r["estado"] == "APROBADA" else "❌"
    lineas.append(f"| {r['regla']} | {emoji} {r['estado']} | {r['cifra']} |")

lineas.append("")
lineas.append("## Resumen")
aprobadas = sum(1 for r in resultados if r["estado"] == "APROBADA")
fallidas = sum(1 for r in resultados if r["estado"] == "FALLIDA")
lineas.append(f"- Reglas APROBADAS: {aprobadas}/8")
lineas.append(f"- Reglas FALLIDAS: {fallidas}/8")
lineas.append("")
lineas.append("## Veredicto general")
veredicto = "APROBADO" if fallidas == 0 else "RECHAZADO"
lineas.append(f"- Veredicto: **{veredicto}**")
lineas.append("")

reporte_path = os.path.join(REPORTES, "reporte_validacion.md")
with open(reporte_path, "w", encoding="utf-8") as f:
    f.write("\n".join(lineas))

# Mostrar en consola
print(f"Reporte escrito en: {reporte_path}")
print("")
print("| Regla | Resultado | Cifra |")
print("| --- | --- | --- |")
for r in resultados:
    emoji = "✅" if r["estado"] == "APROBADA" else "❌"
    print(f"| {r['regla']} | {r['estado']} | {r['cifra']} |")
print("")
print(f"Resumen: {aprobadas} APROBADAS / {fallidas} FALLIDAS")
print(f"Veredicto: {veredicto}")
