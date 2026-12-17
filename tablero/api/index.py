"""Punto de entrada para Vercel.

Importa create_app desde la app del tablero y expone la variable `app`
para que Vercel la sirva como función serverless.
"""
import os
import sys

# Agregar la carpeta tablero al path de Python para importar app
TABLERO_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if TABLERO_DIR not in sys.path:
    sys.path.insert(0, TABLERO_DIR)

from app import create_app

app = create_app()
