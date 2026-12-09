"""Run the authenticated app with waitress."""

from __future__ import annotations

import logging

from waitress import serve

from . import create_app
from .config import Settings


def main() -> None:
    settings = Settings()
    app = create_app(settings)
    logging.getLogger("todo_web").info(
        "listening on http://127.0.0.1:%s", settings.port
    )
    serve(app, host="127.0.0.1", port=settings.port, threads=4)


if __name__ == "__main__":
    main()
