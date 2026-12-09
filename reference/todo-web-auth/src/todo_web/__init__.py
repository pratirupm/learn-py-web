"""The authenticated Flask application factory."""

from __future__ import annotations

from argon2 import PasswordHasher
from flask import Flask
from werkzeug.middleware.proxy_fix import ProxyFix

from . import errors, log, security
from .auth import AuthService
from .clock import Clock, SystemClock
from .config import Settings
from .db import Database
from .mailer import ConsoleMailer, Mailer
from .web import bp


def create_app(
    settings: Settings | None = None,
    *,
    mailer: Mailer | None = None,
    hasher: PasswordHasher | None = None,
    clock: Clock | None = None,
) -> Flask:
    """Build the app and attach its services."""

    current_settings = settings or Settings()
    log.configure(current_settings)
    current_clock = clock or SystemClock()
    current_hasher = hasher or PasswordHasher()

    app = Flask(__name__, static_folder="static", static_url_path="/static")
    if current_settings.trust_proxy:
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_port=1)
    app.config["SETTINGS"] = current_settings
    app.config["MAX_CONTENT_LENGTH"] = 16 * 1024
    app.config["MAX_FORM_MEMORY_SIZE"] = 16 * 1024
    app.config["MAX_FORM_PARTS"] = 100
    app.config["SEND_FILE_MAX_AGE_DEFAULT"] = 86400

    database = Database(current_settings.database_path)
    auth = AuthService(database, current_settings, current_hasher, current_clock)
    limiter = security.RateLimiter(current_clock)
    csrf = security.CSRF(
        current_settings.secret_key.get_secret_value(),
        current_settings.csrf_max_age,
    )
    current_mailer = mailer or ConsoleMailer(
        enabled=current_settings.app_env != "production"
    )

    app.extensions["settings"] = current_settings
    app.extensions["db"] = database
    app.extensions["auth"] = auth
    app.extensions["limiter"] = limiter
    app.extensions["csrf"] = csrf
    app.extensions["mailer"] = current_mailer

    app.register_blueprint(bp)
    security.register(app)
    errors.register(app)

    return app
