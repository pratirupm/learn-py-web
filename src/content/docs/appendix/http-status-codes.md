---
title: HTTP status codes
description: The codes the app uses and the behavior behind each one.
---

| Code | Name | The app uses it when |
|---|---|---|
| 200 | OK | a page or form renders |
| 303 | See Other | a successful change redirects to a `GET` |
| 400 | Bad Request | the filter or reset token is invalid |
| 403 | Forbidden | CSRF is missing, forged, or empty |
| 404 | Not Found | the route or the row does not exist |
| 405 | Method Not Allowed | the path exists, but not for this method |
| 413 | Content Too Large | the request body exceeds the limit |
| 422 | Unprocessable Content | the form arrived, but a value is wrong |
| 429 | Too Many Requests | a rate limit was hit |
| 500 | Internal Server Error | an unexpected exception |
| 503 | Service Unavailable | the database is busy beyond the retry |

## 200 and 303

A read returns `200`. A successful write returns `303` with a `Location`
header. The browser follows with a `GET`, so a refresh does not repeat the
write.

## 400, 403, 404, 405

`400` means the request itself is malformed: an unknown filter, a reset token
with the wrong shape. `403` means the request is understood but refused: the CSRF
token is missing. `404` means the address or the row does not exist. `405` means
the path exists but not for this method; keep the `Allow` header.

A missing row and a row owned by another person both return `404`. The response
does not reveal which one it was.

## 422

The form arrived and a field failed validation. The app re-renders the form with
the error and the draft. The status is `422`, not `200`, because the submission
did not succeed.

## 429

The rate limiter refused the attempt. The response includes `Retry-After` in
seconds. The app does not say whether the email exists.

## 500 and 503

A `500` is an unexpected error. The log has the traceback; the visitor gets a
short page and a request id. A `503` is a temporary capacity problem, such as a
database that stayed locked past the busy timeout. It tells the client to try
again later.

Next: [glossary](/learn-py-web/appendix/glossary/).
