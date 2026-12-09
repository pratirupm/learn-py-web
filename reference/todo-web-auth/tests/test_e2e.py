from __future__ import annotations

from .conftest import get_csrf
from .support import LiveServer


def test_health_over_a_socket(live: LiveServer) -> None:
    with live.client() as client:
        response = client.get("/health")

    assert response.status_code == 200
    assert response.text == "ok"


def test_signup_login_create_and_logout_over_a_socket(live: LiveServer) -> None:
    with live.client() as client:
        token = get_csrf(client, "/signup")
        response = client.post(
            "/signup",
            data={
                "email": "ada@example.com",
                "password": "correct horse battery staple",
                "csrf_token": token,
            },
        )
        assert response.status_code == 303
        assert response.headers["Location"] == "/login"

        token = get_csrf(client, "/login")
        response = client.post(
            "/login",
            data={
                "email": "ada@example.com",
                "password": "correct horse battery staple",
                "csrf_token": token,
            },
        )
        assert response.status_code == 303
        assert "session=" in response.headers.get("Set-Cookie", "")

        token = get_csrf(client, "/")
        response = client.post(
            "/todos",
            data={"title": "over the socket", "csrf_token": token},
        )
        assert response.status_code == 303
        assert "over the socket" in client.get("/").text

        token = get_csrf(client, "/")
        response = client.post("/logout", data={"csrf_token": token})
        assert response.status_code == 303
        assert client.get("/").status_code == 303


def test_csrf_is_required_over_a_socket(live: LiveServer) -> None:
    with live.client() as client:
        response = client.post(
            "/signup",
            data={
                "email": "ada@example.com",
                "password": "correct horse battery staple",
            },
        )

    assert response.status_code == 403


def test_security_headers_over_a_socket(live: LiveServer) -> None:
    with live.client() as client:
        response = client.get("/login")

    assert "default-src 'self'" in response.headers["Content-Security-Policy"]
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Request-ID"]
