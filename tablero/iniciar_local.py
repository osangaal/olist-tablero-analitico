"""Inicia el tablero analítico en http://localhost:5000 (modo local)."""
import os
import sys

TABLERO_DIR = os.path.dirname(os.path.abspath(__file__))
if TABLERO_DIR not in sys.path:
    sys.path.insert(0, TABLERO_DIR)

from app import create_app

app = create_app()

if __name__ == "__main__":
    app.run(host="localhost", port=5000, debug=False)
