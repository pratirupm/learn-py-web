import pytest
from pydantic import ValidationError

from todo_web.web.forms import ForgotForm, ResetForm, form_errors


def test_form_errors_are_friendly() -> None:
    with pytest.raises(ValidationError) as exc:
        ForgotForm(email="nope")
    errors = form_errors(exc.value)
    assert errors["email"] == "Enter a valid email address."


def test_reset_password_validator() -> None:
    with pytest.raises(ValidationError) as exc:
        ResetForm(password="short")
    assert "at least 12" in form_errors(exc.value)["password"]
