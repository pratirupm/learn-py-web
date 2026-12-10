from __future__ import annotations

import re

from conftest import csrf_from


async def test_create_list_and_revoke_token(auth_client, api_client) -> None:
    page = await auth_client.get("/tokens")
    assert page.status_code == 200
    token = csrf_from(page.text)
    response = await auth_client.post(
        "/tokens", data={"name": "script", "write": "1", "csrf_token": token}
    )
    assert response.status_code == 200
    assert "Copy this token now." in response.text
    raw = response.text.split('user-select-all">')[1].split("</code>")[0]
    assert raw.startswith("todo_")

    api_client.headers["Authorization"] = f"Bearer {raw}"
    assert (await api_client.get("/api/v1/tasks")).status_code == 200
    assert (await api_client.post("/api/v1/tasks", json={"title": "via token"})).status_code == 201

    page = await auth_client.get("/tokens")
    assert "script" in page.text
    token = csrf_from(page.text)
    match = re.search(r"/tokens/(\d+)/revoke", page.text)
    assert match is not None
    response = await auth_client.post(
        f"/tokens/{match.group(1)}/revoke", data={"csrf_token": token}
    )
    assert response.status_code == 303
    assert (await api_client.get("/api/v1/tasks")).status_code == 401
