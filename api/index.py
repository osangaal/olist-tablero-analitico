"""Punto de entrada para Vercel (desde la raiz del repositorio).

Redirige al tablero importando su create_app.
"""
import os
import sys

# Agregar tablero/ al path
TABLERO_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tablero")
if TABLERO_DIR not in sys.path:
    sys.path.insert(0, TABLERO_DIR)

from app import create_app

app = create_app()