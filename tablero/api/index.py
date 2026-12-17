"""Punto de entrada para Vercel.

Importa create_app desde la app del tablero y expone la variable `app`
para que Vercel la sirva como funcion serverless.
"""
import os
import sys

# Agregar la carpeta tablero al path para poder importar app
# En Vercel el codigo se ejecuta desde /var/task/
_THIS_DIR = os.path.dirname(os.path.abspath(__file__))
_TABLERO_DIR = os.path.dirname(_THIS_DIR)  # sube de api/ a tablero/
if _TABLERO_DIR not in sys.path:
    sys.path.insert(0, _TABLERO_DIR)

from app import create_app

app = create_app()