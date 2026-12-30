from __future__ import annotations

from flask import Flask

from app.web.api import api_bp
from app.web.routes import web_bp


def register_blueprints(app: Flask) -> None:
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp, url_prefix="/api")
