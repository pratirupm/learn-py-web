from todo_web.services import mailer as mailer_module
from todo_web.services.mailer import ConsoleMailer


def test_console_mailer_hides_the_link_in_production(monkeypatch) -> None:
    calls: list[tuple[object, ...]] = []
    monkeypatch.setattr(mailer_module.logger, "info", lambda *args, **kwargs: calls.append(args))
    ConsoleMailer(show_link=False).send_password_reset(
        "ada@example.com", "https://example.com/reset-password/secret"
    )
    assert calls
    assert "secret" not in str(calls)
    assert "requested" in str(calls)
