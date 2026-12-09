from __future__ import annotations

import pytest
from pydantic import ValidationError

from todo_web.domain import TodoFilter
from todo_web.forms import TodoForm, TodoQuery, form_errors


def test_form_trims_the_title() -> None:
    form = TodoForm.model_validate({"title": "  buy milk  "})
    assert form.title == "buy milk"


def test_form_rejects_an_empty_title() -> None:
    with pytest.raises(ValidationError) as exc:
        TodoForm.model_validate({"title": "   "})

    assert form_errors(exc.value)["title"] == "Task cannot be empty."


def test_query_defaults_to_all() -> None:
    query = TodoQuery.model_validate({})
    assert query.filter is TodoFilter.all
    assert query.done is None


def test_query_maps_filters_to_done_values() -> None:
    assert TodoQuery.model_validate({"filter": "active"}).done == 0
    assert TodoQuery.model_validate({"filter": "done"}).done == 1
    assert TodoQuery.model_validate({"filter": "all"}).done is None


def test_query_rejects_unknown_filters() -> None:
    with pytest.raises(ValidationError):
        TodoQuery.model_validate({"filter": "lol"})
