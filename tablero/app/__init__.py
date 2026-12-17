"""Fábrica de la aplicación Flask del tablero."""
import os
from flask import Flask

from .controllers import main as main_bp


def create_app():
    """Crea y configura la aplicación Flask."""
    app = Flask(
        __name__,
        template_folder=os.path.join(os.path.dirname(__file__), "views", "templates"),
        static_folder=os.path.join(os.path.dirname(__file__), "static"),
    )
    app.register_blueprint(main_bp.bp)
    return app
