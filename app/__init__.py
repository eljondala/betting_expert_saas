from __future__ import annotations

from flask import Flask

from config import get_config
from app.extensions import init_extensions
from app.web import register_blueprints


def create_app(config_object: type | None = None) -> Flask:
    app = Flask(__name__, template_folder="templates", static_folder="static")
    app.config.from_object(config_object or get_config())

    init_extensions(app)
    register_blueprints(app)

    with app.app_context():
        from app.services.task_scheduler import ensure_scheduler_started

        ensure_scheduler_started(app)

    return app
