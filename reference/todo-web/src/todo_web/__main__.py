"""Run the app with Uvicorn."""

from __future__ import annotations

import uvicorn

from .config import Settings


def main() -> None:
    settings = Settings()
    uvicorn.run(
        "todo_web:create_app",
        factory=True,
        host="127.0.0.1",
        port=settings.port,
        reload=settings.app_env == "development",
        proxy_headers=settings.trust_proxy,
        forwarded_allow_ips="*" if settings.trust_proxy else None,
    )


if __name__ == "__main__":
    main()
