# Code style

The reference app is one FastAPI project. Keep the layers visible.

## Python

- Python 3.14, `from __future__ import annotations` in modules that need it.
- Use type hints on public functions and service boundaries.
- Prefer small functions with one job.
- Use `async def` for request handlers, database work, and services that await.
- Use `run_in_threadpool` or `to_thread` for blocking CPU work such as Argon2.
- Keep services free of FastAPI imports. No `Request`, `Response`, or
  `HTTPException` in `services/`.
- Raise domain errors from services. Map them to HTML or JSON at the edge.
- Use Pydantic models at boundaries. A database row becomes a model before it
  reaches a route.

## Layout

- `web/routes.py` and `web/components/` are the MPA.
- `api/routes.py` and `api/schemas.py` are the JSON API.
- `services/` is the shared business logic.
- `queries/*.sql` is the SQL. No SQL in routes or components.
- `migrations/` is the only schema source. Do not use `create_all`.
- `security.py` holds CSRF, headers, rate limits, and token hashing.
- `db.py` owns the async engine and sessions.

## Database

- Every task query includes `user_id`.
- Use bound parameters, never string formatting.
- Use `RETURNING` when the caller needs the changed row.
- Commit in the service after a successful write.
- Tests copy a migrated template database, not a shared file.

## Web

- Every state-changing form is a POST with a CSRF token.
- A successful POST returns 303 and a redirect.
- A validation failure returns 422 and the form with a message.
- Use htpy components; never build HTML with string concatenation.
- The app works with JavaScript disabled.

## API

- Prefix with `/api/v1`.
- Bearer tokens use `Authorization: Bearer ...`.
- Read endpoints require `todos:read`; writes require `todos:write`.
- Use 201 for create, 204 for delete, 401 for authentication, 403 for scope,
  404 for missing or foreign rows, 422 for validation.
- Keep the error envelope `{"error": {"code", "message"}}` stable.
- Response models are separate from domain models.

## Tests

- Service tests cover the rule once.
- Web and API tests cover their adapters.
- Cross-interface tests prove both adapters use the same service.
- Migration tests prove old data survives.
- No sleeps for rate limits or expiry; use a fake clock or a short TTL.
