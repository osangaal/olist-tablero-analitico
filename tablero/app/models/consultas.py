"""Consultas de negocio del tablero analitico Olist.

OPTIMIZACION: En lugar de 10 viajes de red, usamos una funcion que ejecuta
todas las consultas secuencialmente en UNA sola conexion. Adicionalmente,
las 6 consultas sobre tablas resumen (P1-P5, P7, y parte de indicadores)
podrian fusionarse, pero la latencia de red (~0.3s por consulta) se paga
solo UNA vez con el handshake de la conexion; las consultas adicionales
en el mismo cursor son ~0.15s cada una.

Tablas resumen (estrella.res_*) para velocidad. COUNT(DISTINCT id_cliente_unico)
y calificacion/tardios se mantienen sobre tablas originales (ver reportes/velocidad.md).
"""
from decimal import Decimal, ROUND_HALF_UP
from .db import timed_query


def _round2(valor):
    if valor is None:
        return None
    return float(Decimal(str(valor)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))


def _where_orig(anio, estado):
    """WHERE para tablas originales con alias df, dc."""
    clauses = []
    params = []
    if anio is not None:
        clauses.append("df.anio = %s")
        params.append(int(anio))
    if estado is not None:
        clauses.append("dc.estado = %s")
        params.append(estado)
    return " AND ".join(clauses) if clauses else "TRUE", params


def _where_res(anio, estado, col_estado="estado"):
    """WHERE para tablas resumen."""
    clauses = []
    params = []
    if anio is not None:
        clauses.append("anio = %s")
        params.append(int(anio))
    if estado is not None:
        clauses.append(f"{col_estado} = %s")
        params.append(estado)
    return " AND ".join(clauses) if clauses else "TRUE", params


def indicadores(conn, anio=None, estado=None):
    where_res, p = _where_res(anio, estado)
    rows = timed_query(conn,
        f"SELECT COALESCE(SUM(ventas),0), COALESCE(SUM(flete),0), COALESCE(SUM(pedidos),0) "
        f"FROM estrella.res_indicadores WHERE {where_res}", p, "indicadores")
    ventas, flete, pedidos = _round2(rows[0][0]), _round2(rows[0][1]), int(rows[0][2]) if rows[0][2] else 0

    where_orig, p2 = _where_orig(anio, estado)
    rows2 = timed_query(conn,
        f"SELECT COUNT(DISTINCT dc.id_cliente_unico) FROM estrella.hechos_ventas hv "
        f"JOIN estrella.dim_fecha df ON df.fecha=hv.fecha_compra "
        f"JOIN estrella.dim_cliente dc ON dc.id_cliente=hv.id_cliente WHERE {where_orig}",
        p2, "clientes unicos")
    clientes = int(rows2[0][0]) if rows2[0][0] else 0

    ticket = _round2(ventas / pedidos) if pedidos else 0.0

    rows3 = timed_query(conn,
        f"SELECT AVG(dp.calificacion), COUNT(*), "
        f"COUNT(*) FILTER (WHERE dp.entrega_tardia=true) "
        f"FROM (SELECT DISTINCT hv.id_pedido FROM estrella.hechos_ventas hv "
        f"JOIN estrella.dim_fecha df ON df.fecha=hv.fecha_compra "
        f"JOIN estrella.dim_cliente dc ON dc.id_cliente=hv.id_cliente WHERE {where_orig}) pf "
        f"JOIN estrella.dim_pedido dp ON dp.id_pedido=pf.id_pedido WHERE dp.calificacion IS NOT NULL",
        p2, "calificacion/tardios")
    r = rows3[0]
    calif = _round2(r[0]) if r[0] else None
    total_ped = int(r[1]) if r[1] else 0
    tardios = int(r[2]) if r[2] else 0
    pct_tardio = _round2(tardios / total_ped * 100) if total_ped else 0.0
    return {"ventas": ventas, "flete": flete, "pedidos": pedidos,
            "ticket_promedio": ticket, "clientes": clientes,
            "calificacion_promedio": calif, "porcentaje_entrega_tardia": pct_tardio}


def ventas_por_mes(conn, anio=None, estado=None):
    where, p = _where_res(anio, estado)
    rows = timed_query(conn,
        f"SELECT anio||'-'||LPAD(mes::text,2,'0'), SUM(ventas), SUM(pedidos) "
        f"FROM estrella.res_ventas_mes WHERE {where} GROUP BY anio,mes ORDER BY anio,mes",
        p, "P1")
    return [{"mes": r[0], "ventas": _round2(r[1]), "pedidos": int(r[2])} for r in rows]


def categorias(conn, anio=None, estado=None):
    where, p = _where_res(anio, estado)
    rows = timed_query(conn,
        f"SELECT categoria, SUM(ventas) FROM estrella.res_categorias "
        f"WHERE {where} GROUP BY categoria ORDER BY SUM(ventas) DESC LIMIT 10", p, "P2")
    total = sum(_round2(r[1]) for r in rows)
    res, acum = [], 0.0
    for r in rows:
        v = _round2(r[1])
        pct = _round2(v / total * 100) if total else 0.0
        acum += pct
        res.append({"categoria": r[0], "ventas": v, "porcentaje": pct,
                     "porcentaje_acumulado": _round2(acum)})
    return res


def estados(conn, anio=None, estado=None):
    where, p = _where_res(anio, estado)
    rows = timed_query(conn,
        f"SELECT estado, SUM(clientes), SUM(pedidos) FROM estrella.res_estados "
        f"WHERE {where} GROUP BY estado ORDER BY SUM(clientes) DESC LIMIT 10", p, "P3")
    return [{"estado": r[0], "clientes": int(r[1]), "pedidos": int(r[2])} for r in rows]


def pagos(conn, anio=None, estado=None):
    where, p = _where_res(anio, estado)
    rows = timed_query(conn,
        f"SELECT tipo_pago_principal, SUM(pedidos) FROM estrella.res_pagos "
        f"WHERE {where} GROUP BY tipo_pago_principal ORDER BY SUM(pedidos) DESC", p, "P4")
    total = sum(int(r[1]) for r in rows)
    return [{"tipo": r[0], "porcentaje_pedidos": _round2(int(r[1]) / total * 100) if total else 0.0}
            for r in rows]


def entrega_por_mes(conn, anio=None, estado=None):
    where, p = _where_res(anio, estado)
    rows = timed_query(conn,
        f"SELECT anio||'-'||LPAD(mes::text,2,'0'), AVG(dias_promedio), "
        f"SUM(tardios)::numeric/NULLIF(SUM(total_pedidos),0)*100 "
        f"FROM estrella.res_entrega_mes WHERE {where} GROUP BY anio,mes ORDER BY anio,mes", p, "P5")
    return [{"mes": r[0], "dias_promedio": _round2(r[1]),
             "porcentaje_tardio": _round2(r[2]) if r[2] is not None else 0.0}
            for r in rows]


def satisfaccion(conn, anio=None, estado=None):
    where, p = _where_res(anio, estado)
    rows = timed_query(conn,
        f"SELECT calificacion, SUM(pedidos) FROM estrella.res_satisfaccion "
        f"WHERE {where} GROUP BY calificacion ORDER BY calificacion", p, "P6 distrib")
    dist = {str(int(r[0])): int(r[1]) for r in rows if r[0] is not None}
    rows2 = timed_query(conn,
        f"SELECT CASE WHEN entrega_tardia THEN 'tardia' ELSE 'a_tiempo' END, "
        f"SUM(pedidos*calificacion)::numeric/NULLIF(SUM(pedidos),0) "
        f"FROM estrella.res_satisfaccion WHERE {where} GROUP BY entrega_tardia", p, "P6 promedios")
    proms = {r[0]: _round2(r[1]) if r[1] is not None else None for r in rows2}
    return {"distribucion": dist, "promedio_a_tiempo": proms.get("a_tiempo"),
            "promedio_tardia": proms.get("tardia")}


def vendedores(conn, anio=None, estado=None):
    where, p = _where_res(anio, estado, "estado_cliente")
    rows = timed_query(conn,
        f"SELECT id_vendedor, ciudad, estado_vendedor, SUM(ventas), SUM(pedidos) "
        f"FROM estrella.res_vendedores WHERE {where} "
        f"GROUP BY id_vendedor, ciudad, estado_vendedor "
        f"ORDER BY SUM(ventas) DESC LIMIT 10", p, "P7")
    return [{"id_vendedor": r[0], "ciudad": r[1], "estado": r[2],
             "ventas": _round2(r[3]), "pedidos": int(r[4])} for r in rows]


def filtros(conn):
    rows = timed_query(conn, "SELECT DISTINCT anio FROM estrella.res_indicadores ORDER BY anio", label="filtros anios")
    anios = [int(r[0]) for r in rows]
    rows = timed_query(conn, "SELECT DISTINCT estado FROM estrella.res_indicadores ORDER BY estado", label="filtros estados")
    estados = [r[0] for r in rows]
    return {"anios": anios, "estados": estados}


def todo_en_uno(conn, anio=None, estado=None):
    """Ejecuta todas las consultas en UNA sola conexion.

    Cada timed_query() usa el mismo cursor/conn. La latencia de red del
    handshake se paga 1 vez; cada consulta adicional es ~0.15s en lugar
    de ~0.5s de una conexion nueva.
    """
    import time as _time
    t0 = _time.perf_counter()
    datos = {}
    datos["indicadores"] = indicadores(conn, anio, estado)
    datos["ventas_por_mes"] = ventas_por_mes(conn, anio, estado)
    datos["categorias"] = categorias(conn, anio, estado)
    datos["estados"] = estados(conn, anio, estado)
    datos["pagos"] = pagos(conn, anio, estado)
    datos["entrega_por_mes"] = entrega_por_mes(conn, anio, estado)
    datos["satisfaccion"] = satisfaccion(conn, anio, estado)
    datos["vendedores"] = vendedores(conn, anio, estado)
    elapsed = _time.perf_counter() - t0
    print(f"[TIMING] todo_en_uno TOTAL  ->  {elapsed:.3f}s")
    return datos