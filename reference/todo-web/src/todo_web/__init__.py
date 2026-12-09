"""The Flask application factory."""

from __future__ import annotations

from flask import Flask

from . import errors, log
from .config import Settings
from .db import Database
from .web import bp


def create_app(settings: Settings | None = None) -> Flask:
    """Build the app and attach its database."""

    current_settings = settings or Settings()
    log.configure(current_settings)

    app = Flask(__name__, static_folder="static", static_url_path="/static")
    app.config["SETTINGS"] = current_settings
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400

    database = Database(current_settings.database_path)
    app.extensions["db"] = database
    app.extensions["settings"] = current_settings

    app.register_blueprint(bp)
    errors.register(app)
    log.install_request_logging(app)

    return app
