"""Conexion a Supabase (PostgreSQL) para el tablero analitico.

Lee DATABASE_URL con python-dotenv. Busca .env en la raiz del proyecto;
en Vercel la variable viene del entorno. Usa sslmode=require.
Siempre cierra la conexion tras cada uso.

Provee get_connection() para abrir una conexion y timed_query() para ejecutar
una consulta midiendo su duracion y registrandola en consola.
"""
import os
import time
from dotenv import load_dotenv
import psycopg2

PROJECT_ROOT = os.path.dirname(
    os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
)
ENV_PATH = os.path.join(PROJECT_ROOT, ".env")


def get_connection():
    """Abre una conexion a Supabase con sslmode=require.

    Retorna el objeto connection. El llamador es responsable de cerrarla
    con connection.close() tras terminar su uso.
    """
    load_dotenv(ENV_PATH)
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL no esta configurada en el entorno ni en .env")
    conn = psycopg2.connect(database_url, sslmode="require")
    return conn


def timed_query(conn, query, params=None, label=""):
    """Ejecuta una consulta, mide su duracion y la registra en consola.

    Args:
        conn: conexion psycopg2.
        query: string SQL.
        params: tupla de parametros opcionales.
        label: nombre descriptivo para el log.

    Returns:
        Lista de filas (resultado de cur.fetchall()).
    """
    start = time.perf_counter()
    with conn.cursor() as cur:
        if params:
            cur.execute(query, params)
        else:
            cur.execute(query)
        rows = cur.fetchall()
    elapsed = time.perf_counter() - start
    label_show = label or query[:60]
    print(f"[TIMING] {label_show}  ->  {elapsed:.3f}s")
    return rows