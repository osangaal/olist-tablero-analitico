"""05_publicar_supabase.py - Publica el modelo estrella de olist.duckdb en Supabase.

Lee DATABASE_URL del .env con python-dotenv. Si no existe o sigue siendo el
placeholder, se detiene con un mensaje claro (sin imprimir la cadena ni la
contraseña).

Lee las 6 tablas del esquema estrella de olist.duckdb (solo lectura) y las
replica en Supabase bajo el esquema `estrella`, con tipos de PostgreSQL,
claves primarias y índices. Compara al final y verifica consistencia.
"""
import os
import re
import sys
import urllib.parse
import duckdb
import numpy as np
import pandas as pd
from dotenv import load_dotenv
import psycopg2
from psycopg2.extras import execute_values

BASE = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.join(BASE, "..")
ENV_PATH = os.path.join(PROJECT_ROOT, ".env")
DB_PATH = os.path.join(PROJECT_ROOT, "olist.duckdb")
REPORT_PATH = os.path.join(PROJECT_ROOT, "reportes", "publicacion_supabase.md")

TABLES = [
    "dim_cliente",
    "dim_producto",
    "dim_vendedor",
    "dim_fecha",
    "dim_pedido",
    "hechos_ventas",
]

# Mapeo de tipos DuckDB -> PostgreSQL para cada tabla
PG_COLUMNS = {
    "dim_cliente": [
        ("id_cliente", "TEXT"),
        ("id_cliente_unico", "TEXT"),
        ("ciudad", "TEXT"),
        ("estado", "TEXT"),
    ],
    "dim_producto": [
        ("id_producto", "TEXT"),
        ("categoria", "TEXT"),
        ("categoria_ingles", "TEXT"),
        ("peso_g", "NUMERIC(12,2)"),
    ],
    "dim_vendedor": [
        ("id_vendedor", "TEXT"),
        ("ciudad", "TEXT"),
        ("estado", "TEXT"),
    ],
    "dim_fecha": [
        ("fecha", "DATE"),
        ("anio", "INTEGER"),
        ("trimestre", "INTEGER"),
        ("mes", "INTEGER"),
        ("dia", "INTEGER"),
        ("dia_semana", "INTEGER"),
    ],
    "dim_pedido": [
        ("id_pedido", "TEXT"),
        ("estado", "TEXT"),
        ("tipo_pago_principal", "TEXT"),
        ("total_pagado", "NUMERIC(12,2)"),
        ("n_pagos", "INTEGER"),
        ("calificacion", "INTEGER"),
        ("dias_entrega", "INTEGER"),
        ("entrega_tardia", "BOOLEAN"),
        ("fecha_inconsistente", "BOOLEAN"),
    ],
    "hechos_ventas": [
        ("id_pedido", "TEXT"),
        ("numero_item", "INTEGER"),
        ("id_cliente", "TEXT"),
        ("id_producto", "TEXT"),
        ("id_vendedor", "TEXT"),
        ("fecha_compra", "DATE"),
        ("precio", "NUMERIC(12,2)"),
        ("flete", "NUMERIC(12,2)"),
        ("total", "NUMERIC(12,2)"),
    ],
}

# Clave primaria por tabla
PRIMARY_KEYS = {
    "dim_cliente": "id_cliente",
    "dim_producto": "id_producto",
    "dim_vendedor": "id_vendedor",
    "dim_fecha": "fecha",
    "dim_pedido": "id_pedido",
    "hechos_ventas": "(id_pedido, numero_item)",
}

# Índices adicionales en hechos_ventas
INDEXES_HECHOS = [
    "idx_hechos_fecha_compra ON estrella.hechos_ventas (fecha_compra)",
    "idx_hechos_id_pedido ON estrella.hechos_ventas (id_pedido)",
    "idx_hechos_id_cliente ON estrella.hechos_ventas (id_cliente)",
    "idx_hechos_id_producto ON estrella.hechos_ventas (id_producto)",
    "idx_hechos_id_vendedor ON estrella.hechos_ventas (id_vendedor)",
]

BATCH_SIZE = 5000


def to_native(val):
    """Convierte NaN/NaT de pandas y tipos numpy a tipos nativos de Python para psycopg2."""
    if val is None:
        return None
    # Tipos numpy -> tipos nativos de Python
    if isinstance(val, (np.integer,)):
        return int(val)
    if isinstance(val, (np.floating,)):
        return float(val)
    if isinstance(val, (np.bool_,)):
        return bool(val)
    # Timestamps de pandas/numpy
    if isinstance(val, (pd.Timestamp,)):
        return val.to_pydatetime()
    try:
        if pd.isna(val):
            return None
    except (TypeError, ValueError):
        pass
    return val


def main():
    # ------------------------------------------------------------
    # 1. Leer DATABASE_URL del .env
    # ------------------------------------------------------------
    load_dotenv(ENV_PATH)
    database_url = os.getenv("DATABASE_URL")

    if not database_url or database_url.strip() == "" or "PEGUE_AQUI_SU_CADENA" in database_url:
        print("ERROR: DATABASE_URL no está configurada en .env.")
        print("Configure la variable DATABASE_URL con la cadena de conexión a Supabase y vuelva a ejecutar.")
        sys.exit(1)

    # Codificar la contraseña en la URL (percent-encoding) para caracteres especiales
    # como [, ], *, @, etc. que pueden romper la autenticación.
    # Se hace sobre la cadena bruta ANTES de urlparse para evitar que corchetes
    # sin codificar se interpreten como delimitadores de host IPv6.
    import re as _re

    def _encode_password_in_url(url: str) -> str:
        """Codifica solo la contraseña de una URL postgres://usuario:pass@host:.../db."""
        m = re.match(r"^([a-z+]+://)([^:]+):([^@]+)(@.*)$", url)
        if not m:
            return url
        scheme, user, password, rest = m.groups()
        encoded_password = urllib.parse.quote(password, safe="")
        return f"{scheme}{user}:{encoded_password}{rest}"

    database_url = _encode_password_in_url(database_url)

    # Nunca imprimimos la cadena de conexión ni la contraseña.
    print("DATABASE_URL leída desde .env (oculta por seguridad).")

    # ------------------------------------------------------------
    # 2. Leer tablas del esquema estrella de olist.duckdb (solo lectura)
    # ------------------------------------------------------------
    con_duck = duckdb.connect(DB_PATH, read_only=True)
    dataframes = {}
    row_counts_duck = {}
    for t in TABLES:
        df = con_duck.execute(f"SELECT * FROM estrella.{t}").fetchdf()
        # Convertir NaN/NaT a None para compatibilidad con psycopg2
        df = df.where(pd.notna(df), None)
        dataframes[t] = df
        row_counts_duck[t] = len(df)
        print(f"Leído {t} desde olist.duckdb: {len(df):,} filas")

    # Suma de precio en DuckDB (para comparación final)
    suma_precio_duck = con_duck.execute("SELECT COALESCE(SUM(precio), 0) FROM estrella.hechos_ventas").fetchone()[0]
    con_duck.close()

    # ------------------------------------------------------------
    # 3-9. Conectar a Supabase, crear esquema, tablas, insertar, índices
    # ------------------------------------------------------------
    conn = psycopg2.connect(database_url, sslmode="require")
    conn.autocommit = False
    cur = conn.cursor()

    try:
        # Crear esquema estrella si no existe
        cur.execute("CREATE SCHEMA IF NOT EXISTS estrella")
        conn.commit()
        print("Esquema `estrella` creado (si no existía) en Supabase.")

        row_counts_sup = {}
        suma_precio_sup = None

        for t in TABLES:
            cols = PG_COLUMNS[t]
            col_defs = ", ".join(f'"{c}" {pgtype}' for c, pgtype in cols)
            pk = PRIMARY_KEYS[t]

            # Borrar si existe y volver a crear
            # pk puede ser '"id_cliente"' (simple) o '(id_pedido, numero_item)' (compuesto)
            if pk.startswith("("):
                pk_clause = pk
            else:
                pk_clause = f"({pk})"
            cur.execute(f'DROP TABLE IF EXISTS estrella."{t}" CASCADE')
            cur.execute(f'CREATE TABLE estrella."{t}" ({col_defs}, PRIMARY KEY {pk_clause})')
            conn.commit()
            print(f"Tabla estrella.{t} creada en Supabase.")

            # Insertar por lotes de 5000
            df = dataframes[t]
            col_names = [c for c, _ in cols]
            total = len(df)
            inserted = 0
            for start in range(0, total, BATCH_SIZE):
                batch = df.iloc[start:start + BATCH_SIZE]
                values = [tuple(to_native(v) for v in row) for row in batch.itertuples(index=False, name=None)]
                placeholders = ", ".join(["%s"] * len(col_names))
                insert_sql = f'INSERT INTO estrella."{t}" ({", ".join(f"{c}" for c in col_names)}) VALUES %s'
                execute_values(cur, insert_sql, values, page_size=BATCH_SIZE)
                conn.commit()
                inserted += len(values)
                print(f"  {t}: {inserted:,} / {total:,} filas insertadas")

            row_counts_sup[t] = inserted
            print(f"  {t}: completado ({inserted:,} filas)")

        # Índices en hechos_ventas
        for idx_sql in INDEXES_HECHOS:
            cur.execute(f"CREATE INDEX IF NOT EXISTS {idx_sql}")
            conn.commit()
            print(f"Índice creado: {idx_sql}")

        # Suma de precio en Supabase (para comparación final)
        cur.execute("SELECT COALESCE(SUM(precio), 0) FROM estrella.hechos_ventas")
        suma_precio_sup = cur.fetchone()[0]

    except Exception as e:
        conn.rollback()
        # No mostrar la cadena de conexión. Solo el tipo de error.
        print(f"ERROR al publicar en Supabase: {type(e).__name__}: {e}")
        sys.exit(1)
    finally:
        cur.close()
        conn.close()

    # ------------------------------------------------------------
    # 8. Comparar DuckDB vs Supabase
    # ------------------------------------------------------------
    lineas = []
    lineas.append("# Publicación en Supabase")
    lineas.append("")
    lineas.append(f"Fecha de publicación: {pd.Timestamp.now().strftime('%Y-%m-%d %H:%M:%S')}")
    lineas.append("")
    lineas.append("Base de datos destino: Supabase (esquema `estrella`, conexión con sslmode=require)")
    lineas.append("")
    lineas.append("## Comparativa de filas por tabla")
    lineas.append("")
    lineas.append("| Tabla | Filas en DuckDB | Filas en Supabase | Coincide |")
    lineas.append("| --- | --- | --- | --- |")

    todo_coincide = True
    for t in TABLES:
        d = row_counts_duck[t]
        s = row_counts_sup[t]
        coincide = "SÍ" if d == s else "NO"
        if d != s:
            todo_coincide = False
        lineas.append(f"| `{t}` | {d:,} | {s:,} | {coincide} |")

    # Comparar suma de precio
    coincide_suma = "SÍ" if abs(float(suma_precio_duck) - float(suma_precio_sup)) < 0.01 else "NO"
    if coincide_suma == "NO":
        todo_coincide = False
    lineas.append("")
    lineas.append("## Comparativa de suma de precio (hechos_ventas)")
    lineas.append("")
    lineas.append(f"- Suma de precio en DuckDB: {float(suma_precio_duck):,.2f}")
    lineas.append(f"- Suma de precio en Supabase: {float(suma_precio_sup):,.2f}")
    lineas.append(f"- Coincide: {coincide_suma}")
    lineas.append("")

    if todo_coincide:
        lineas.append("## Veredicto")
        lineas.append("")
        lineas.append("Publicación exitosa: todas las tablas y la suma de precio coinciden entre DuckDB y Supabase.")
    else:
        lineas.append("## Veredicto")
        lineas.append("")
        lineas.append("ERROR: hay diferencias entre DuckDB y Supabase. Revise los datos antes de continuar.")

    os.makedirs(os.path.dirname(REPORT_PATH), exist_ok=True)
    with open(REPORT_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lineas))

    print("\n" + "\n".join(lineas))

    if not todo_coincide:
        sys.exit(1)


if __name__ == "__main__":
    main()
