"""Rutas Flask del tablero analitico Olist.

Optimizaciones:
1. Una sola conexion por peticion (todas las consultas en el mismo cursor).
2. Cache en memoria de 10 minutos (TTL) para cada combinacion de filtros.
3. Las consultas se ejecutan secuencialmente en una sola conexion: cada una
   es un round-trip a Supabase, pero se evita el overhead de 10 conexiones
   separadas (~0.2s cada una).
"""
import os
import json
import time
import threading
from flask import Blueprint, jsonify, render_template, request
from ..models import db, consultas

bp = Blueprint("main", __name__)

# Cache en memoria: {clave: (timestamp, datos)}
_cache = {}
_cache_lock = threading.Lock()
CACHE_TTL = 600  # 10 minutos


def _cache_get(key):
    with _cache_lock:
        entry = _cache.get(key)
        if entry is None:
            return None
        ts, data = entry
        if time.time() - ts > CACHE_TTL:
            del _cache[key]
            return None
        return data


def _cache_set(key, data):
    with _cache_lock:
        _cache[key] = (time.time(), data)


def _cache_key(anio, estado):
    return f"datos:{anio}:{estado}"


@bp.route("/")
def index():
    return render_template("index.html")


@bp.route("/api/filtros")
def api_filtros():
    cache_key = "filtros"
    cached = _cache_get(cache_key)
    if cached is not None:
        print(f"[CACHE] filtros desde memoria")
        return jsonify(cached)

    t0 = time.perf_counter()
    conn = db.get_connection()
    try:
        datos = consultas.filtros(conn)
        _cache_set(cache_key, datos)
        elapsed = time.perf_counter() - t0
        print(f"[TIMING] api_filtros total  ->  {elapsed:.3f}s")
        return jsonify(datos)
    except Exception as e:
        print(f"[ERROR] api_filtros: {e}")
        return jsonify({"error": "No se pudieron obtener los filtros"}), 500
    finally:
        conn.close()


@bp.route("/api/datos")
def api_datos():
    t0 = time.perf_counter()
    anio = request.args.get("anio", type=int)
    estado = request.args.get("estado", type=str)

    cache_key = _cache_key(anio, estado)
    cached = _cache_get(cache_key)
    if cached is not None:
        elapsed = time.perf_counter() - t0
        print(f"[CACHE] datos {cache_key} desde memoria  ->  {elapsed*1000:.1f}ms")
        return jsonify(cached)

    # Una sola conexion para todas las consultas
    conn = db.get_connection()
    try:
        datos = consultas.todo_en_uno(conn, anio, estado)
        elapsed = time.perf_counter() - t0
        print(f"[TIMING] /api/datos TOTAL  ->  {elapsed:.3f}s")

        _cache_set(cache_key, datos)
        print(f"[CACHE] datos {cache_key} guardados en memoria")
        return jsonify(datos)
    except Exception as e:
        print(f"[ERROR] api_datos: {e}")
        return jsonify({"error": "Error al consultar la base de datos"}), 500
    finally:
        conn.close()


@bp.route("/salud")
def salud():
    try:
        conn = db.get_connection()
        with conn.cursor() as cur:
            cur.execute("SELECT 1")
            cur.fetchone()
        conn.close()
        return jsonify({"estado": "ok", "mensaje": "Conexion a Supabase correcta"})
    except Exception as e:
        return jsonify({"estado": "error", "mensaje": "No se pudo conectar a Supabase"}), 500