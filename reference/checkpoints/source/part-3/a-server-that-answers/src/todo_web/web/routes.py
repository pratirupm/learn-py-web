"""Server-rendered MPA routes."""

from __future__ import annotations

from collections.abc import AsyncIterator
from typing import Annotated
from urllib.parse import quote

from fastapi import APIRouter, Depends, Form, Request
from fastapi.responses import HTMLResponse, PlainTextResponse, RedirectResponse, Response
from pydantic import ValidationError
from sqlalchemy.ext.asyncio import AsyncSession

from ..errors import Conflict, InvalidInput, NotFound, Unauthorized
from ..models import TaskFilter, User
from ..services import tasks as task_service
from ..services.auth import AuthService
from ..services.sessions import SessionService
from ..services.tokens import TokenService
from .components import auth as auth_pages
from .components import tasks as task_pages
from .components import tokens as token_pages
from .components.layout import error_page, message_page
from .forms import ForgotForm, LoginForm, ResetForm, SignupForm, form_errors

router = APIRouter()


class LoginRequired(Exception):
    pass


async def get_session(request: Request) -> AsyncIterator[AsyncSession]:
    async with request.app.state.db.session() as session:
        yield session


async def current_user(
    request: Request, session: Annotated[AsyncSession, Depends(get_session)]
) -> User | None:
    sessions: SessionService = request.app.state.sessions
    return await sessions.get_user(session, request.cookies.get("session"))


async def require_user(user: Annotated[User | None, Depends(current_user)]) -> User:
    if user is None:
        raise LoginRequired()
    return user


def _html(element: object, status_code: int = 200) -> HTMLResponse:
    return HTMLResponse(str(element), status_code=status_code)


def _login_redirect(request: Request) -> RedirectResponse:
    target = request.url.path
    if request.url.query:
        target += "?" + request.url.query
    return RedirectResponse(f"/login?next={quote(target, safe='/')}", status_code=303)


def _safe_next(value: str | None) -> str:
    if value and value.startswith("/") and not value.startswith("//"):
        return value
    return "/tasks"


def _bad_csrf(request: Request) -> HTMLResponse:
    return _html(
        error_page(
            403,
            "The form expired or was tampered with. Go back, reload, and try again.",
            request.state.request_id,
            token=request.state.csrf_token,
        ),
        403,
    )


def _csrf_ok(request: Request, form_token: str) -> bool:
    return request.app.state.csrf.validate(request.cookies.get("csrf"), form_token)


def _set_session(response: RedirectResponse, request: Request, raw: str) -> None:
    settings = request.app.state.settings
    response.set_cookie(
        "session",
        raw,
        httponly=True,
        samesite="lax",
        secure=settings.secure_cookies,
        max_age=settings.session_ttl,
        path="/",
    )


def _clear_session(response: RedirectResponse) -> None:
    response.delete_cookie("session", path="/")


def _task_filter(value: str) -> TaskFilter:
    try:
        return TaskFilter(value)
    except ValueError:
        return TaskFilter.all


@router.get("/health", response_class=PlainTextResponse)
async def health() -> str:
    return "ok"


@router.get("/")
async def root() -> RedirectResponse:
    return RedirectResponse("/tasks", status_code=307)


@router.get("/tasks", response_class=HTMLResponse)
async def tasks_page(
    request: Request,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    filter: str = "all",
) -> HTMLResponse:
    current = _task_filter(filter)
    tasks = await task_service.list_tasks(session, user_id=user.id, status=current)
    counts = await task_service.task_counts(session, user_id=user.id)
    return _html(
        task_pages.tasks_page(
            tasks,
            current,
            counts,
            user,
            request.state.csrf_token,
        )
    )


@router.post("/tasks", response_class=HTMLResponse)
async def create_task(
    request: Request,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    title: Annotated[str, Form()] = "",
    category: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    try:
        await task_service.create_task(session, user_id=user.id, title=title, category=category)
    except InvalidInput as exc:
        current = TaskFilter.all
        tasks = await task_service.list_tasks(session, user_id=user.id)
        counts = await task_service.task_counts(session, user_id=user.id)
        return _html(
            task_pages.tasks_page(
                tasks,
                current,
                counts,
                user,
                request.state.csrf_token,
                error=exc.errors.get("title") or exc.errors.get("category"),
                draft=title,
                category=category,
            ),
            422,
        )
    return RedirectResponse("/tasks", status_code=303)


@router.post("/tasks/{task_id}/toggle", response_class=HTMLResponse)
async def toggle_task(
    request: Request,
    task_id: int,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    try:
        await task_service.toggle_task(session, user_id=user.id, task_id=task_id)
    except NotFound:
        return _html(
            error_page(
                404,
                "That task does not exist.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            404,
        )
    return RedirectResponse("/tasks", status_code=303)


@router.get("/tasks/{task_id}/edit", response_class=HTMLResponse)
async def edit_page(
    request: Request,
    task_id: int,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> HTMLResponse:
    try:
        task = await task_service.get_task(session, user_id=user.id, task_id=task_id)
    except NotFound:
        return _html(
            error_page(
                404,
                "That task does not exist.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            404,
        )
    return _html(task_pages.edit_page(task, user, request.state.csrf_token))


@router.post("/tasks/{task_id}", response_class=HTMLResponse)
async def update_task(
    request: Request,
    task_id: int,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    title: Annotated[str, Form()] = "",
    category: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    try:
        await task_service.update_task(
            session,
            user_id=user.id,
            task_id=task_id,
            title=title,
            category=category,
        )
    except InvalidInput as exc:
        task = await task_service.get_task(session, user_id=user.id, task_id=task_id)
        return _html(
            task_pages.edit_page(
                task,
                user,
                request.state.csrf_token,
                error=exc.errors.get("title") or exc.errors.get("category"),
                draft=title,
                category=category,
            ),
            422,
        )
    except NotFound:
        return _html(
            error_page(
                404,
                "That task does not exist.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            404,
        )
    return RedirectResponse("/tasks", status_code=303)


@router.get("/tasks/{task_id}/delete", response_class=HTMLResponse)
async def delete_page(
    request: Request,
    task_id: int,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> HTMLResponse:
    try:
        task = await task_service.get_task(session, user_id=user.id, task_id=task_id)
    except NotFound:
        return _html(
            error_page(
                404,
                "That task does not exist.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            404,
        )
    return _html(task_pages.delete_page(task, user, request.state.csrf_token))


@router.post("/tasks/{task_id}/delete", response_class=HTMLResponse)
async def delete_task(
    request: Request,
    task_id: int,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    try:
        await task_service.delete_task(session, user_id=user.id, task_id=task_id)
    except NotFound:
        return _html(
            error_page(
                404,
                "That task does not exist.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            404,
        )
    return RedirectResponse("/tasks", status_code=303)


@router.get("/tokens", response_class=HTMLResponse)
async def tokens_page(
    request: Request,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
) -> HTMLResponse:
    tokens: TokenService = request.app.state.tokens
    items = await tokens.list_for_user(session, user_id=user.id)
    return _html(token_pages.tokens_page(items, user, request.state.csrf_token))


@router.post("/tokens", response_class=HTMLResponse)
async def create_token(
    request: Request,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    name: Annotated[str, Form()] = "",
    write: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    scopes = ("todos:read", "todos:write") if write else ("todos:read",)
    tokens: TokenService = request.app.state.tokens
    raw = await tokens.create(session, user_id=user.id, name=name, scopes=scopes)
    items = await tokens.list_for_user(session, user_id=user.id)
    return _html(token_pages.tokens_page(items, user, request.state.csrf_token, new_token=raw))


@router.post("/tokens/{token_id}/revoke", response_class=HTMLResponse)
async def revoke_token(
    request: Request,
    token_id: int,
    user: Annotated[User, Depends(require_user)],
    session: Annotated[AsyncSession, Depends(get_session)],
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    tokens: TokenService = request.app.state.tokens
    await tokens.revoke(session, user_id=user.id, token_id=token_id)
    return RedirectResponse("/tokens", status_code=303)


@router.get("/signup", response_class=HTMLResponse)
async def signup_page(request: Request) -> HTMLResponse:
    return _html(auth_pages.signup_page(request.state.csrf_token))


@router.post("/signup", response_class=HTMLResponse)
async def signup(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    email: Annotated[str, Form()] = "",
    password: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    limiter = request.app.state.rate_limiter
    key = f"signup:{request.client.host if request.client else 'unknown'}"
    if not limiter.allow(key, 5, 60):
        return _html(
            error_page(
                429,
                "Too many signup attempts. Wait a minute and try again.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            429,
        )
    auth: AuthService = request.app.state.auth
    try:
        form = SignupForm(email=email, password=password)
    except ValidationError as exc:
        return _html(
            auth_pages.signup_page(request.state.csrf_token, form_errors(exc), email=email),
            422,
        )
    try:
        await auth.signup(
            session,
            email=str(form.email),
            password=form.password.get_secret_value(),
        )
    except (Conflict, InvalidInput):
        return RedirectResponse("/login?notice=created", status_code=303)
    return RedirectResponse("/login?notice=created", status_code=303)


@router.get("/login", response_class=HTMLResponse)
async def login_page(request: Request, next: str = "/tasks") -> HTMLResponse:
    return _html(auth_pages.login_page(request.state.csrf_token))


@router.post("/login", response_class=HTMLResponse)
async def login(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    email: Annotated[str, Form()] = "",
    password: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
    next: Annotated[str, Form()] = "/tasks",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    limiter = request.app.state.rate_limiter
    key = f"login:{request.client.host if request.client else 'unknown'}"
    if not limiter.allow(key, 5, 60):
        return _html(
            error_page(
                429,
                "Too many login attempts. Wait a minute and try again.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            429,
        )
    auth: AuthService = request.app.state.auth
    try:
        form = LoginForm(email=email, password=password)
    except ValidationError as exc:
        return _html(
            auth_pages.login_page(request.state.csrf_token, form_errors(exc), email=email),
            422,
        )
    user = await auth.authenticate(
        session, email=str(form.email), password=form.password.get_secret_value()
    )
    if user is None:
        return _html(
            auth_pages.login_page(
                request.state.csrf_token,
                {"form": "Email or password is incorrect."},
                email=email,
            ),
            401,
        )
    sessions: SessionService = request.app.state.sessions
    await sessions.delete(session, request.cookies.get("session"))
    raw = await sessions.create(session, user_id=user.id)
    response = RedirectResponse(_safe_next(next), status_code=303)
    _set_session(response, request, raw)
    return response


@router.post("/logout")
async def logout(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    csrf_token: Annotated[str, Form()] = "",
) -> RedirectResponse:
    if not _csrf_ok(request, csrf_token):
        return RedirectResponse("/tasks", status_code=303)
    sessions: SessionService = request.app.state.sessions
    await sessions.delete(session, request.cookies.get("session"))
    response = RedirectResponse("/login", status_code=303)
    _clear_session(response)
    return response


@router.get("/forgot-password", response_class=HTMLResponse)
async def forgot_page(request: Request) -> HTMLResponse:
    return _html(auth_pages.forgot_page(request.state.csrf_token))


@router.post("/forgot-password", response_class=HTMLResponse)
async def forgot(
    request: Request,
    session: Annotated[AsyncSession, Depends(get_session)],
    email: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    limiter = request.app.state.rate_limiter
    key = f"forgot:{request.client.host if request.client else 'unknown'}"
    if not limiter.allow(key, 3, 60):
        return _html(
            error_page(
                429,
                "Too many reset requests. Wait a minute and try again.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            429,
        )
    auth: AuthService = request.app.state.auth
    try:
        form = ForgotForm(email=email)
    except ValidationError as exc:
        return _html(
            auth_pages.forgot_page(request.state.csrf_token, form_errors(exc), email=email),
            422,
        )
    await auth.create_reset(session, email=str(form.email))
    return _html(
        message_page(
            "Check your email",
            "If that address is registered, a reset link is on its way.",
            token=request.state.csrf_token,
        )
    )


@router.get("/reset-password/{raw}", response_class=HTMLResponse)
async def reset_page(
    request: Request,
    raw: str,
    session: Annotated[AsyncSession, Depends(get_session)],
) -> Response:
    auth: AuthService = request.app.state.auth
    if not await auth.validate_reset(session, raw):
        return _html(
            error_page(
                400,
                "That reset link is invalid or has expired.",
                request.state.request_id,
                token=request.state.csrf_token,
            ),
            400,
        )
    return _html(auth_pages.reset_page(raw, request.state.csrf_token))


@router.post("/reset-password/{raw}", response_class=HTMLResponse)
async def reset_password(
    request: Request,
    raw: str,
    session: Annotated[AsyncSession, Depends(get_session)],
    password: Annotated[str, Form()] = "",
    csrf_token: Annotated[str, Form()] = "",
) -> Response:
    if not _csrf_ok(request, csrf_token):
        return _bad_csrf(request)
    auth: AuthService = request.app.state.auth
    try:
        form = ResetForm(password=password)
    except ValidationError as exc:
        return _html(
            auth_pages.reset_page(raw, request.state.csrf_token, form_errors(exc)),
            422,
        )
    try:
        await auth.reset_password(session, raw=raw, password=form.password.get_secret_value())
    except (InvalidInput, Unauthorized) as exc:
        if isinstance(exc, InvalidInput):
            message = exc.errors.get("password", "Choose a valid password.")
            status_code = 422
        else:
            message = str(exc)
            status_code = 400
        return _html(
            auth_pages.reset_page(raw, request.state.csrf_token, {"password": message}),
            status_code,
        )
    return RedirectResponse("/login?notice=reset", status_code=303)
