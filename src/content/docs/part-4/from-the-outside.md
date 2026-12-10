---
title: From the outside
description: Run the real server and check it with curl and HTTP-level tests.
---

The async test client is fast, but it skips the network. Before calling the app
done, run the real server and talk to it over a socket.

## New words

| Word | Meaning |
| --- | --- |
| end-to-end test | a test that goes through the real server and HTTP |
| redirect | a response that points the client at another URL |
| cookie jar | the client's stored cookies |

## Run it

```console
$ uv run uvicorn todo_web:create_app --factory --port 3000
INFO:     Uvicorn running on http://127.0.0.1:3000
```

In another terminal:

```console
$ curl -fsS http://127.0.0.1:3000/health
ok
$ curl -sI http://127.0.0.1:3000/tasks | head -3
HTTP/1.1 303 See Other
location: /login?next=/tasks
```

The `/tasks` route redirects because there is no session. That is the same
behavior the tests see.

## The HTTP test

The suite uses `httpx.AsyncClient` with `ASGITransport`. That exercises routing,
middleware, sessions, cookies, and forms without opening a port.

<!-- verify: tests/test_web_auth.py -->
```python title="tests/test_web_auth.py"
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
```

The test client keeps cookies between requests, so a login followed by a page
request behaves like a browser. The redirect and the cookie are both checked.

## What the outside test adds

A live server catches things the in-process client cannot: port binding, proxy
headers, startup errors, and a missing static file. Run both. The fast tests
give you a tight loop; the live check gives you confidence in the real entry
point.

## Save this step

```console
$ git add .
$ git commit -m "Check the app from the outside"
```

Next, the app grows accounts without starting a second project.

## What the fast tests miss

The in-process client does not bind a port, load the real static files, or run
the container entry point. A live check catches a missing file, a bad startup
command, and a proxy header problem.

Keep both: the fast tests for the inner loop, and one live check before a
deploy.

## Check yourself

Stop the database file's directory from being writable and start the app. The
health route still answers, but a task page fails. That tells you the health
route is shallow. Decide whether your deploy needs a deeper readiness check.

The live check is also the place to confirm that the static CSS and fonts load. A page can render and still look broken.

Next: [A task belongs to a user](/learn-py-web/part-5/accounts-and-the-schema/).
