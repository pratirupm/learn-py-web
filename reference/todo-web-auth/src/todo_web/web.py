"""Routes for the authenticated todo app."""

from __future__ import annotations

from flask import Blueprint, g, redirect, request, url_for
from flask.typing import ResponseReturnValue
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError

from .components.auth import (
    forgot_page,
    login_page,
    reset_page,
    signup_page,
)
from .components.layout import message_page
from .components.todos import delete_page, edit_page, index_page
from .errors import BadRequest, NotFound, RateLimited
from .forms import (
    ForgotForm,
    LoginForm,
    ResetForm,
    SignupForm,
    TodoForm,
    TodoQuery,
    first_error,
    form_errors,
)
from .models import Todo, User
from .security import (
    clear_session_cookie,
    client_ip,
    csrf_token,
    current_user,
    get_auth,
    get_db,
    get_limiter,
    get_mailer,
    get_settings,
    login_required,
    rotate_csrf,
    session_token,
    set_session_cookie,
)

bp = Blueprint("web", __name__)


def _todos(user: User, done: int | None) -> list[Todo]:
    rows = get_db().queries.list_todos(user_id=user.id, done=done)
    return [Todo.model_validate(row) for row in rows]


def _counts(user: User) -> tuple[int, int, int]:
    row = get_db().queries.todo_counts(user_id=user.id)
    return int(row["total"]), int(row["active"]), int(row["done"])


def _filter() -> TodoQuery:
    try:
        return TodoQuery.model_validate(request.args.to_dict())
    except ValidationError as exc:
        raise BadRequest("Invalid filter.") from exc


def _render_index(
    user: User,
    query: TodoQuery,
    error: str | None = None,
    draft: str = "",
    category: str = "",
) -> str:
    return str(
        index_page(
            _todos(user, query.done),
            query.filter,
            _counts(user),
            user,
            csrf_token(),
            error=error,
            draft=draft,
            category=category,
        )
    )


@bp.get("/health")
def health() -> str:
    return "ok"


@bp.get("/")
@login_required
def index() -> str:
    user = current_user()
    assert user is not None
    return _render_index(user, _filter())


@bp.post("/todos")
@login_required
def create() -> ResponseReturnValue:
    user = current_user()
    assert user is not None

    try:
        form = TodoForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return (
            _render_index(
                user,
                _filter(),
                error=first_error(exc),
                draft=request.form.get("title", ""),
                category=request.form.get("category", ""),
            ),
            422,
        )

    get_db().queries.create_todo(
        user_id=user.id,
        title=form.title,
        category=form.category,
        created_at=get_auth().clock.now(),
    )
    return redirect(url_for("web.index"), code=303)


@bp.post("/todos/<int:todo_id>/toggle")
@login_required
def toggle(todo_id: int) -> ResponseReturnValue:
    user = current_user()
    assert user is not None
    affected = get_db().queries.toggle_todo(todo_id=todo_id, user_id=user.id)
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)


@bp.get("/todos/<int:todo_id>/delete")
@login_required
def confirm_delete(todo_id: int) -> str:
    user = current_user()
    assert user is not None
    row = get_db().queries.get_todo(todo_id=todo_id, user_id=user.id)
    if row is None:
        raise NotFound()
    return str(delete_page(Todo.model_validate(row), user, csrf_token()))


@bp.post("/todos/<int:todo_id>/delete")
@login_required
def delete(todo_id: int) -> ResponseReturnValue:
    user = current_user()
    assert user is not None
    affected = get_db().queries.delete_todo(todo_id=todo_id, user_id=user.id)
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)


@bp.get("/todos/<int:todo_id>/edit")
@login_required
def edit(todo_id: int) -> str:
    user = current_user()
    assert user is not None
    row = get_db().queries.get_todo(todo_id=todo_id, user_id=user.id)
    if row is None:
        raise NotFound()
    return str(edit_page(Todo.model_validate(row), user, csrf_token()))


@bp.post("/todos/<int:todo_id>")
@login_required
def update(todo_id: int) -> ResponseReturnValue:
    user = current_user()
    assert user is not None
    row = get_db().queries.get_todo(todo_id=todo_id, user_id=user.id)
    if row is None:
        raise NotFound()

    try:
        form = TodoForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return (
            str(
                edit_page(
                    Todo.model_validate(row),
                    user,
                    csrf_token(),
                    error=first_error(exc),
                    draft=request.form.get("title", ""),
                    category=request.form.get("category", ""),
                )
            ),
            422,
        )

    affected = get_db().queries.update_todo(
        todo_id=todo_id,
        user_id=user.id,
        title=form.title,
        category=form.category,
    )
    if affected == 0:
        raise NotFound()
    return redirect(url_for("web.index"), code=303)


@bp.get("/signup")
def signup() -> ResponseReturnValue:
    if current_user() is not None:
        return redirect(url_for("web.index"), code=303)
    return str(signup_page(csrf_token()))


@bp.post("/signup")
def signup_post() -> ResponseReturnValue:
    settings = get_settings()
    retry = get_limiter().retry_after(
        f"signup:{client_ip()}",
        settings.signup_limit,
        settings.signup_window,
    )
    if retry:
        raise RateLimited(retry)

    try:
        form = SignupForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return (
            str(
                signup_page(
                    csrf_token(),
                    errors=form_errors(exc),
                    email=request.form.get("email", ""),
                )
            ),
            422,
        )

    try:
        get_auth().create_user(form.email, form.password.get_secret_value())
    except IntegrityError:
        return redirect(url_for("web.login"), code=303)

    return redirect(url_for("web.login"), code=303)


@bp.get("/login")
def login() -> ResponseReturnValue:
    if current_user() is not None:
        return redirect(url_for("web.index"), code=303)
    return str(login_page(csrf_token()))


@bp.post("/login")
def login_post() -> ResponseReturnValue:
    settings = get_settings()
    try:
        form = LoginForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return (
            str(
                login_page(
                    csrf_token(),
                    errors=form_errors(exc),
                    email=request.form.get("email", ""),
                )
            ),
            422,
        )

    retry = get_limiter().retry_after(
        f"login-ip:{client_ip()}",
        settings.login_ip_limit,
        settings.login_ip_window,
    )
    if retry:
        raise RateLimited(retry)

    retry = get_limiter().retry_after(
        f"login:{client_ip()}:{form.email}",
        settings.login_limit,
        settings.login_window,
    )
    if retry:
        raise RateLimited(retry)

    user = get_auth().authenticate(form.email, form.password.get_secret_value())
    if user is None:
        return (
            str(
                login_page(
                    csrf_token(),
                    errors={"email": "Invalid email or password."},
                    email=form.email,
                )
            ),
            422,
        )

    old_token = session_token()
    if old_token:
        get_auth().delete_session(old_token)

    token = get_auth().create_session(user.id)
    g.user = user
    g.session_token = token
    rotate_csrf(get_auth().token_hash(token))

    response = redirect(url_for("web.index"), code=303)
    set_session_cookie(response, token)
    return response


@bp.post("/logout")
def logout() -> ResponseReturnValue:
    get_auth().delete_session(session_token())
    g.user = None
    g.session_token = None
    rotate_csrf("anon")

    response = redirect(url_for("web.login"), code=303)
    clear_session_cookie(response)
    return response


@bp.get("/forgot-password")
def forgot() -> str:
    return str(forgot_page(csrf_token()))


@bp.post("/forgot-password")
def forgot_post() -> tuple[str, int] | str:
    settings = get_settings()
    retry = get_limiter().retry_after(
        f"forgot:{client_ip()}",
        settings.forgot_limit,
        settings.forgot_window,
    )
    if retry:
        raise RateLimited(retry)

    try:
        form = ForgotForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return (
            str(
                forgot_page(
                    csrf_token(),
                    errors=form_errors(exc),
                    email=request.form.get("email", ""),
                )
            ),
            422,
        )

    user = get_auth().user_by_email(form.email)
    if user is not None:
        token = get_auth().create_reset(user.id)
        link = f"{settings.base_url.rstrip('/')}/reset-password/{token}"
        get_mailer().send(
            user.email,
            "Reset your password",
            f"Open this link to choose a new password:\n\n{link}\n",
        )

    return str(
        message_page(
            "Check your email",
            "If that email is registered, a reset link has been sent.",
        )
    )


@bp.get("/reset-password/<token>")
def reset(token: str) -> str:
    if get_auth().reset_by_token(token) is None:
        raise BadRequest("Invalid or expired reset link.")
    return str(reset_page(token, csrf_token()))


@bp.post("/reset-password/<token>")
def reset_post(token: str) -> ResponseReturnValue:
    settings = get_settings()
    retry = get_limiter().retry_after(
        f"reset:{client_ip()}",
        settings.reset_limit,
        settings.reset_window,
    )
    if retry:
        raise RateLimited(retry)

    reset = get_auth().reset_by_token(token)
    if reset is None:
        raise BadRequest("Invalid or expired reset link.")

    try:
        form = ResetForm.model_validate(request.form.to_dict())
    except ValidationError as exc:
        return (
            str(reset_page(token, csrf_token(), errors=form_errors(exc))),
            422,
        )

    if not get_auth().reset_password(reset, form.password.get_secret_value()):
        raise BadRequest("Invalid or expired reset link.")
    g.user = None
    g.session_token = None
    rotate_csrf("anon")

    response = redirect(url_for("web.login"), code=303)
    clear_session_cookie(response)
    return response
