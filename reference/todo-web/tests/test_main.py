import todo_web.__main__ as main


def test_main_uses_settings(monkeypatch) -> None:
    called = {}
    monkeypatch.setattr(main.uvicorn, "run", lambda *args, **kwargs: called.update(kwargs))
    main.main()
    assert called["factory"] is True
    assert called["port"] == 8000
