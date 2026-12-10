"""Application factory for the MPA and the JSON API."""

from __future__ import annotations

from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException as StarletteHTTPException

from .api.routes import router as api_router
from .config import Settings
from .db import Database
from .errors import Conflict, DomainError, Forbidden, InvalidInput, NotFound, Unauthorized
from .log import RequestContextMiddleware, configure, logger
from .security import CSRF, CSRFMiddleware, RateLimiter, SecurityHeadersMiddleware
from .services.auth import AuthService
from .services.mailer import ConsoleMailer, Mailer
from .services.sessions import SessionService
from .services.tokens import TokenService
from .web.components.layout import error_page
from .web.routes import LoginRequired
from .web.routes import router as web_router

STATUS_FOR = {
    NotFound: 404,
    InvalidInput: 422,
    Conflict: 409,
    Unauthorized: 401,
    Forbidden: 403,
}
CODE_FOR = {
    NotFound: "not_found",
    InvalidInput: "invalid_input",
    Conflict: "conflict",
    Unauthorized: "unauthorized",
    Forbidden: "forbidden",
}


def _wants_json(request: Request) -> bool:
    return request.url.path.startswith("/api/")


def _request_id(request: Request) -> str | None:
    return getattr(request.state, "request_id", None)


def _csrf(request: Request) -> str:
    return getattr(request.state, "csrf_token", "")


def create_app(settings: Settings | None = None, *, mailer: Mailer | None = None) -> FastAPI:
    current = settings or Settings()
    configure(current)

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        yield
        await app.state.db.dispose()

    app = FastAPI(
        title="Todo API",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url=None,
        openapi_url="/api/openapi.json",
        lifespan=lifespan,
    )
    app.state.settings = current
    app.state.db = Database(current.database_path)
    app.state.csrf = CSRF(current.secret_key.get_secret_value())
    app.state.rate_limiter = RateLimiter()
    app.state.mailer = mailer or ConsoleMailer(show_link=current.app_env != "production")
    app.state.auth = AuthService(current, cast(Mailer, app.state.mailer))
    app.state.sessions = SessionService(current)
    app.state.tokens = TokenService()

    app.add_middleware(CSRFMiddleware, csrf=app.state.csrf, secure_cookies=current.secure_cookies)
    app.add_middleware(SecurityHeadersMiddleware, production=current.app_env == "production")
    app.add_middleware(RequestContextMiddleware)

    app.mount("/static", StaticFiles(directory="src/todo_web/static"), name="static")

    app.include_router(web_router)
    app.include_router(api_router)

    @app.exception_handler(LoginRequired)
    async def login_required(request: Request, _exc: LoginRequired) -> RedirectResponse:
        from urllib.parse import quote

        target = request.url.path
        if request.url.query:
            target += "?" + request.url.query
        return RedirectResponse(f"/login?next={quote(target, safe='/')}", status_code=303)

    @app.exception_handler(DomainError)
    async def domain_error(request: Request, exc: DomainError) -> Response:
        status_code = 400
        code = "error"
        for kind, value in STATUS_FOR.items():
            if isinstance(exc, kind):
                status_code = value
                code = CODE_FOR[kind]
                break
        message = str(exc) or "Request failed."
        if _wants_json(request):
            body: dict[str, object] = {"error": {"code": code, "message": message}}
            if isinstance(exc, InvalidInput):
                body["error"] = {"code": code, "message": message, "fields": exc.errors}
            return JSONResponse(body, status_code=status_code)
        return HTMLResponse(
            str(error_page(status_code, message, _request_id(request), token=_csrf(request))),
            status_code=status_code,
        )

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> Response:
        if _wants_json(request):
            return JSONResponse(
                {
                    "error": {
                        "code": "invalid_input",
                        "message": "The request body is invalid.",
                        "fields": {str(error["loc"][-1]): error["msg"] for error in exc.errors()},
                    }
                },
                status_code=422,
            )
        return HTMLResponse(
            str(
                error_page(
                    422,
                    "Check the highlighted fields and try again.",
                    _request_id(request),
                    token=_csrf(request),
                )
            ),
            status_code=422,
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_error(request: Request, exc: StarletteHTTPException) -> Response:
        codes = {
            401: "unauthorized",
            403: "forbidden",
            404: "not_found",
            422: "invalid_input",
            429: "rate_limited",
        }
        if _wants_json(request):
            return JSONResponse(
                {
                    "error": {
                        "code": codes.get(exc.status_code, "http_error"),
                        "message": str(exc.detail),
                    }
                },
                status_code=exc.status_code,
                headers=getattr(exc, "headers", None),
            )
        return HTMLResponse(
            str(
                error_page(
                    exc.status_code,
                    str(exc.detail),
                    _request_id(request),
                    token=_csrf(request),
                )
            ),
            status_code=exc.status_code,
        )

    @app.exception_handler(Exception)
    async def unhandled(request: Request, exc: Exception) -> Response:
        logger.exception("unhandled error", exc_info=exc)
        if _wants_json(request):
            return JSONResponse(
                {"error": {"code": "internal_error", "message": "Internal server error."}},
                status_code=500,
            )
        return HTMLResponse(
            str(
                error_page(
                    500,
                    "Something went wrong. The request id helps us find it.",
                    _request_id(request),
                    token=_csrf(request),
                )
            ),
            status_code=500,
        )

    return app
