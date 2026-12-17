"""Pipeline 06: Crea tablas resumen en Supabase para acelerar el tablero.

Las tablas se crean en el esquema 'estrella' con prefijo 'res_'.
Se puede volver a ejecutar sin fallar (usa DROP TABLE IF EXISTS + CREATE TABLE).
Cada tabla tiene los datos preagregados por las dimensiones que usan los filtros
(año, estado), más la dimensión específica de cada pregunta.

Tablas creadas:
- res_ventas_mes:     (anio, mes, estado) → SUM(precio), SUM(flete), COUNT(DISTINCT id_pedido)
- res_categorias:     (anio, estado, categoria) → SUM(precio)
- res_estados:        (anio, estado) → COUNT(DISTINCT id_cliente_unico), COUNT(DISTINCT hv.id_pedido)
- res_pagos:          (anio, estado, tipo_pago_principal) → COUNT(DISTINCT id_pedido)
- res_entrega_mes:    (anio, mes, estado) → AVG(dias_entrega), COUNT tardíos, COUNT total (dias_entrega NOT NULL)
- res_satisfaccion:   (anio, estado, calificacion, entrega_tardia) → COUNT(DISTINCT id_pedido)
- res_vendedores:     (anio, estado_cliente, id_vendedor, ciudad, estado_vendedor) → SUM(precio), COUNT(DISTINCT id_pedido)
- res_indicadores:    (anio, estado) → SUM(precio), SUM(flete), COUNT(DISTINCT id_pedido), COUNT(DISTINCT id_cliente_unico)
"""

import os
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import execute_values

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))
DATABASE_URL = os.getenv("DATABASE_URL")


def get_conn():
    return psycopg2.connect(DATABASE_URL, sslmode="require")


def drop_tables(cur):
    """Elimina tablas resumen existentes."""
    tables = [
        "res_ventas_mes",
        "res_categorias",
        "res_estados",
        "res_pagos",
        "res_entrega_mes",
        "res_satisfaccion",
        "res_vendedores",
        "res_indicadores",
    ]
    for t in tables:
        cur.execute(f"DROP TABLE IF EXISTS estrella.{t} CASCADE")


def create_ventas_mes(cur):
    cur.execute("""
        CREATE TABLE estrella.res_ventas_mes AS
        SELECT
            df.anio,
            df.mes,
            dc.estado,
            SUM(hv.precio) AS ventas,
            SUM(hv.flete) AS flete,
            COUNT(DISTINCT hv.id_pedido) AS pedidos
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
        JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
        GROUP BY df.anio, df.mes, dc.estado
    """)
    cur.execute("CREATE INDEX idx_res_ventas_mes ON estrella.res_ventas_mes (anio, estado, mes)")
    print("  [OK] res_ventas_mes")


def create_categorias(cur):
    cur.execute("""
        CREATE TABLE estrella.res_categorias AS
        SELECT
            df.anio,
            dc.estado,
            dp.categoria,
            SUM(hv.precio) AS ventas
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
        JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
        JOIN estrella.dim_producto dp ON dp.id_producto = hv.id_producto
        GROUP BY df.anio, dc.estado, dp.categoria
    """)
    cur.execute("CREATE INDEX idx_res_categorias ON estrella.res_categorias (anio, estado, categoria)")
    print("  [OK] res_categorias")


def create_estados(cur):
    cur.execute("""
        CREATE TABLE estrella.res_estados AS
        SELECT
            df.anio,
            dc.estado,
            COUNT(DISTINCT dc.id_cliente_unico) AS clientes,
            COUNT(DISTINCT hv.id_pedido) AS pedidos
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
        JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
        GROUP BY df.anio, dc.estado
    """)
    cur.execute("CREATE INDEX idx_res_estados ON estrella.res_estados (anio, estado)")
    print("  [OK] res_estados")


def create_pagos(cur):
    cur.execute("""
        CREATE TABLE estrella.res_pagos AS
        SELECT
            df.anio,
            dc.estado,
            dp.tipo_pago_principal,
            COUNT(DISTINCT hv.id_pedido) AS pedidos
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
        JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
        JOIN estrella.dim_pedido dp ON dp.id_pedido = hv.id_pedido
        GROUP BY df.anio, dc.estado, dp.tipo_pago_principal
    """)
    cur.execute("CREATE INDEX idx_res_pagos ON estrella.res_pagos (anio, estado)")
    print("  [OK] res_pagos")


def create_entrega_mes(cur):
    cur.execute("""
        CREATE TABLE estrella.res_entrega_mes AS
        SELECT
            df.anio,
            df.mes,
            dc.estado,
            AVG(dp.dias_entrega) AS dias_promedio,
            COUNT(*) FILTER (WHERE dp.entrega_tardia = true) AS tardios,
            COUNT(*) AS total_pedidos
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
        JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
        JOIN estrella.dim_pedido dp ON dp.id_pedido = hv.id_pedido
        WHERE dp.dias_entrega IS NOT NULL
        GROUP BY df.anio, df.mes, dc.estado
    """)
    cur.execute("CREATE INDEX idx_res_entrega_mes ON estrella.res_entrega_mes (anio, estado, mes)")
    print("  [OK] res_entrega_mes")


def create_satisfaccion(cur):
    cur.execute("""
        CREATE TABLE estrella.res_satisfaccion AS
        SELECT
            df.anio,
            dc.estado,
            dp.calificacion,
            dp.entrega_tardia,
            COUNT(DISTINCT hv.id_pedido) AS pedidos
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
        JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
        JOIN estrella.dim_pedido dp ON dp.id_pedido = hv.id_pedido
        WHERE dp.calificacion IS NOT NULL
        GROUP BY df.anio, dc.estado, dp.calificacion, dp.entrega_tardia
    """)
    cur.execute("CREATE INDEX idx_res_satisfaccion ON estrella.res_satisfaccion (anio, estado)")
    print("  [OK] res_satisfaccion")


def create_vendedores(cur):
    cur.execute("""
        CREATE TABLE estrella.res_vendedores AS
        SELECT
            df.anio,
            dc.estado AS estado_cliente,
            dv.id_vendedor,
            dv.ciudad,
            dv.estado AS estado_vendedor,
            SUM(hv.precio) AS ventas,
            COUNT(DISTINCT hv.id_pedido) AS pedidos
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
        JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
        JOIN estrella.dim_vendedor dv ON dv.id_vendedor = hv.id_vendedor
        GROUP BY df.anio, dc.estado, dv.id_vendedor, dv.ciudad, dv.estado
    """)
    cur.execute("CREATE INDEX idx_res_vendedores ON estrella.res_vendedores (anio, estado_cliente)")
    print("  [OK] res_vendedores")


def create_indicadores(cur):
    """Nota: COUNT(DISTINCT id_cliente_unico) se mantiene sobre tabla original en consultas
    porque el mismo cliente único puede comprar en varios años/estados.
    Esta tabla sirve para SUM(precio) y COUNT(DISTINCT id_pedido) preagregados por año-estado."""
    cur.execute("""
        CREATE TABLE estrella.res_indicadores AS
        SELECT
            df.anio,
            dc.estado,
            SUM(hv.precio) AS ventas,
            SUM(hv.flete) AS flete,
            COUNT(DISTINCT hv.id_pedido) AS pedidos
        FROM estrella.hechos_ventas hv
        JOIN estrella.dim_fecha df ON df.fecha = hv.fecha_compra
        JOIN estrella.dim_cliente dc ON dc.id_cliente = hv.id_cliente
        GROUP BY df.anio, dc.estado
    """)
    cur.execute("CREATE INDEX idx_res_indicadores ON estrella.res_indicadores (anio, estado)")
    print("  [OK] res_indicadores")


def main():
    conn = get_conn()
    cur = conn.cursor()
    print("Creando tablas resumen en esquema estrella...")
    drop_tables(cur)
    create_ventas_mes(cur)
    create_categorias(cur)
    create_estados(cur)
    create_pagos(cur)
    create_entrega_mes(cur)
    create_satisfaccion(cur)
    create_vendedores(cur)
    create_indicadores(cur)
    conn.commit()

    # Verificar filas
    tables = [
        "res_ventas_mes", "res_categorias", "res_estados", "res_pagos",
        "res_entrega_mes", "res_satisfaccion", "res_vendedores", "res_indicadores",
    ]
    print("\nFilas en tablas resumen:")
    for t in tables:
        cur.execute(f"SELECT COUNT(*) FROM estrella.{t}")
        cnt = cur.fetchone()[0]
        print(f"  {t:25s} {cnt:>8} filas")

    cur.close()
    conn.close()
    print("\n[OK] Tablas resumen creadas correctamente.")


if __name__ == "__main__":
    main()