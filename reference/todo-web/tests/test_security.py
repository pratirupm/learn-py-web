from __future__ import annotations

from conftest import csrf_from


async def test_security_headers(client) -> None:
    response = await client.get("/login")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "frame-ancestors 'none'" in response.headers["content-security-policy"]
    assert response.headers["referrer-policy"] == "same-origin"


async def test_request_id_header(client) -> None:
    response = await client.get("/health")
    assert response.status_code == 200
    assert response.headers["x-request-id"]


async def test_csrf_cookie_is_set_and_form_matches(client) -> None:
    page = await client.get("/login")
    token = csrf_from(page.text)
    assert token in client.cookies.get("csrf")
    response = await client.post(
        "/login",
        data={"email": "ada@example.com", "password": "x", "csrf_token": "forged"},
    )
    assert response.status_code == 403
