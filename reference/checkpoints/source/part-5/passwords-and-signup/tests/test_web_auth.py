from __future__ import annotations

from conftest import csrf_from

from todo_web.queries import QUERIES


async def _token(client, path="/signup") -> str:
    response = await client.get(path)
    assert response.status_code == 200
    return csrf_from(response.text)


async def test_signup_login_logout(client, db_session) -> None:
    token = await _token(client)
    response = await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/login?notice=created"

    token = await _token(client, "/login")
    response = await client.post(
        "/login",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/tasks"
    assert "session" in response.cookies

    page = await client.get("/tasks")
    assert page.status_code == 200
    token = csrf_from(page.text)
    response = await client.post("/logout", data={"csrf_token": token})
    assert response.status_code == 303
    assert (await client.get("/tasks")).status_code == 303


async def test_duplicate_signup_is_generic(client, db_session) -> None:
    token = await _token(client)
    data = {
        "email": "ada@example.com",
        "password": "correct horse battery staple",
        "csrf_token": token,
    }
    assert (await client.post("/signup", data=data)).status_code == 303
    token = await _token(client)
    data["csrf_token"] = token
    response = await client.post("/signup", data=data)
    assert response.status_code == 303
    assert response.headers["location"] == "/login?notice=created"
    count = await QUERIES["real_user_count"].execute(db_session)
    assert count == 1


async def test_login_rejects_bad_password(client, db_session) -> None:
    token = await _token(client)
    await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    token = await _token(client, "/login")
    response = await client.post(
        "/login",
        data={
            "email": "ada@example.com",
            "password": "wrong password",
            "csrf_token": token,
        },
    )
    assert response.status_code == 401
    assert "Email or password is incorrect." in response.text


async def test_login_rate_limit(client, db_session) -> None:
    token = await _token(client, "/login")
    for _ in range(5):
        response = await client.post(
            "/login",
            data={
                "email": "nobody@example.com",
                "password": "wrong password",
                "csrf_token": token,
            },
        )
        assert response.status_code == 401
    response = await client.post(
        "/login",
        data={
            "email": "nobody@example.com",
            "password": "wrong password",
            "csrf_token": token,
        },
    )
    assert response.status_code == 429


async def test_password_reset_flow(client, mailer) -> None:
    token = await _token(client)
    await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    token = await _token(client, "/forgot-password")
    response = await client.post(
        "/forgot-password",
        data={"email": "ada@example.com", "csrf_token": token},
    )
    assert response.status_code == 200
    assert "Check your email" in response.text
    assert mailer.messages
    _, link = mailer.messages[0]
    raw = link.rsplit("/", 1)[-1]

    page = await client.get(f"/reset-password/{raw}")
    assert page.status_code == 200
    token = csrf_from(page.text)
    response = await client.post(
        f"/reset-password/{raw}",
        data={"password": "a new correct horse battery", "csrf_token": token},
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/login?notice=reset"

    login = await client.get("/login")
    token = csrf_from(login.text)
    response = await client.post(
        "/login",
        data={
            "email": "ada@example.com",
            "password": "a new correct horse battery",
            "csrf_token": token,
        },
    )
    assert response.status_code == 303


async def test_reset_link_is_single_use(client, mailer) -> None:
    token = await _token(client)
    await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    token = await _token(client, "/forgot-password")
    await client.post(
        "/forgot-password",
        data={"email": "ada@example.com", "csrf_token": token},
    )
    raw = mailer.messages[0][1].rsplit("/", 1)[-1]
    page = await client.get(f"/reset-password/{raw}")
    token = csrf_from(page.text)
    assert (
        await client.post(
            f"/reset-password/{raw}",
            data={"password": "a new correct horse battery", "csrf_token": token},
        )
    ).status_code == 303
    assert (await client.get(f"/reset-password/{raw}")).status_code == 400
    response = await client.post(
        f"/reset-password/{raw}",
        data={"password": "another correct horse battery", "csrf_token": token},
    )
    assert response.status_code == 400
    assert "invalid or has expired" in response.text


async def test_signup_form_errors(client) -> None:
    token = await _token(client)
    response = await client.post(
        "/signup",
        data={"email": "not-an-email", "password": "short", "csrf_token": token},
    )
    assert response.status_code == 422
    assert "Enter a valid email address." in response.text
    assert "Password must be at least 12 characters." in response.text


async def test_reset_form_errors_and_invalid_token(client, mailer) -> None:
    token = await _token(client)
    await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    token = await _token(client, "/forgot-password")
    await client.post(
        "/forgot-password",
        data={"email": "ada@example.com", "csrf_token": token},
    )
    raw = mailer.messages[0][1].rsplit("/", 1)[-1]
    page = await client.get(f"/reset-password/{raw}")
    token = csrf_from(page.text)
    response = await client.post(
        f"/reset-password/{raw}", data={"password": "short", "csrf_token": token}
    )
    assert response.status_code == 422
    assert "Password must be at least 12 characters." in response.text
    assert (await client.get("/reset-password/not-a-token")).status_code == 400


async def test_logout_without_csrf_does_not_log_out(client) -> None:
    token = await _token(client)
    await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    token = await _token(client, "/login")
    await client.post(
        "/login",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    response = await client.post("/logout", data={"csrf_token": "forged"})
    assert response.status_code == 303
    assert (await client.get("/tasks")).status_code == 200


async def test_login_next_rejects_external_url(client) -> None:
    token = await _token(client)
    await client.post(
        "/signup",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    token = await _token(client, "/login")
    response = await client.post(
        "/login?next=https://evil.example",
        data={
            "email": "ada@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    assert response.status_code == 303
    assert response.headers["location"] == "/tasks"


async def test_signup_rate_limit(client) -> None:
    token = await _token(client)
    for index in range(5):
        response = await client.post(
            "/signup",
            data={
                "email": f"user{index}@example.com",
                "password": "correct horse battery staple",
                "csrf_token": token,
            },
        )
        assert response.status_code == 303
    response = await client.post(
        "/signup",
        data={
            "email": "user5@example.com",
            "password": "correct horse battery staple",
            "csrf_token": token,
        },
    )
    assert response.status_code == 429
