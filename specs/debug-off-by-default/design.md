---
slug: debug-off-by-default
title: Debug pages off by default and Secure cookies on HTTPS
author: Yasin Serhat Peker
area: backend
status: active
created: 2026-12-18 00:24
updated: 2026-12-18 00:27
---

# Design — Debug pages off by default and Secure cookies on HTTPS

## Approach

Today one value decides two unrelated things. They are separated:

| Question | Decided by |
|---|---|
| Are debug pages shown? | `SENTINEL_DEBUG`, off unless `true` |
| Are cookies `Secure`? | The scheme of `SENTINEL_PUBLIC_URL` |

| `SENTINEL_PUBLIC_URL` | Debug allowed | Cookies `Secure` | `X-Forwarded-Proto` trusted |
|---|---|---|---|
| Not set, or local `http` | Yes | No | No |
| Local `https` | Yes | Yes | Yes |
| Public `https` | No: startup stops | Yes | Yes |
| Public `http` | Startup stops | – | – |

"Local" means `localhost`, `127.0.0.1` or `[::1]`, as in `configurable-sign-in-origins`.

**Debug.** If someone forgets a setting, the result is the safe one. `docker-compose.yml` passes
the value to `api` only; the workers do not need it, and debug makes them keep every database
query in memory.

**Cookies.** `public_address` also returns whether the address is `https`. `settings.py` uses it for
`SESSION_COOKIE_SECURE` and `CSRF_COOKIE_SECURE`, and the four `set_cookie` calls read
`SESSION_COOKIE_SECURE`. The flag comes from configuration and never from the request, so a wrong
proxy header cannot remove it.

**Public `http`.** Browsers drop `Secure` cookies on plain HTTP, so sign-in would fail without an
explanation, and cookies without the flag would be readable on the network. A clear startup error
is better than either.

**HTTPS behind a proxy.** The proxy ends HTTPS and Django sees plain HTTP. When the configured
address is `https`, `SECURE_PROXY_SSL_HEADER` is set for `X-Forwarded-Proto`. Django then applies
its stricter CSRF check to requests without an `Origin` header. The proxy must overwrite the
header. Port 8000 must not be reachable from outside, which the guide will state.

**Startup.** `runserver` works with debug off because `ALLOWED_HOSTS` is set. The check in
`ensure_local_additive_schema` is removed: the command adds one optional column that is on a fixed
list, does nothing when it exists, and runs right after `makemigrations` and `migrate`, which have
no such check.

**Logging.** Django's own logger prints to the console only in debug. `LOGGING` gets a `django` entry
that uses the existing console handler, so tracebacks stay in the container log, now with the
request ID.

## Blocking decisions

### Data ownership and retention

- Status: `not_applicable: no data is stored, changed or deleted; the additive column already exists in the models`
- Migration required: no

### Authentication and query visibility

- Status: `confirmed`
- Access mode and scope: who can sign in does not change. Cookies become `Secure` on `https`.
- Denial behaviour: an unsafe combination of settings stops startup.

### Mutation, audit and logging

- Status: `confirmed`
- State-changing paths: none added. `ensure_local_additive_schema` runs without debug.
- Audit and safe logging decision: the log keeps the tracebacks it holds today. They contain no variable values, and Django logs the path without its query.

### Telemetry contract and privacy

- Status: `not_applicable: no telemetry or external request changes`

### Operational safety

- Status: `confirmed`
- Retry/idempotency, fault-injection controls and rollback: a refused address stops the API and the worker, a refused debug setting only the API; correcting it and recreating the services recovers. Reverting the change restores today's behaviour. No data is involved.

## Probe findings

Measured on 2026-12-18 on the code of `a1aa036`, in a disposable container without network, with the
test settings:

| Check | Debug on | Debug off |
|---|---|---|
| `GET /api/nope/` | 404, 22,922 bytes with the route list | 404, 179 bytes |
| Unhandled error in a view | 500, 114,949 bytes with the traceback | 500, 145 bytes |
| Traceback in the log | Yes | No: nothing from Django's logger |
| `ensure_local_additive_schema` | Not measured here; runs in the stack | Stops with `local_additive_schema_repair_requires_debug` |
| `runserver` | Not measured here; runs in the stack | Starts; `/api/health/` answers 200 |

With `SECURE_PROXY_SSL_HEADER` set, a request with `X-Forwarded-Proto: https` counts as HTTPS.

From the source:

- `backend/entrypoint.sh` — `set -eu`, so the refused command ends the container before `runserver`.
- `views/auth.py:69`, `views/sso.py:196` and `:238`, `views/social.py:62` — `secure=not settings.DEBUG`.
- Django's test runner always sets `DEBUG` to off, so present tests never ran with the real value.
- `docker-compose.yml` publishes port 8000, so a client could send `X-Forwarded-Proto` directly to the API.
- The health check, the collector and the demo services call `http://api:8000`, so Django must not redirect to `https`.
- Nothing in the backend builds an absolute address from a request; all use `PUBLIC_URL`.

## Rejected alternatives

| Option | Why not |
|---|---|
| Debug on when the address is local | `SENTINEL_PUBLIC_URL` defaults to a local address, so forgetting it would show debug pages |
| Cookies `Secure` whenever debug is off | Local HTTP sign-in would break in some browsers as soon as debug is off |
| Cookies `Secure` when the request is HTTPS | A missing proxy header would silently remove the flag |
| A separate setting for `Secure` cookies | It could disagree with `SENTINEL_PUBLIC_URL` |
| `SECURE_SSL_REDIRECT` and HSTS in Django | Breaks internal HTTP callers; the dashboard page is not served by Django |
| Run `ensure_local_additive_schema` only in debug | An old database without the column could then fail |
| A production server in this change | Adds a dependency and solves half: the dashboard also runs on a development server |

## API and data contract

- Endpoints, fields and response shapes: unchanged. Unhandled errors return a short page.
- New setting: `SENTINEL_DEBUG` (`true` or anything else).
- Compatibility: local developers who want debug pages set `SENTINEL_DEBUG=true`. An installation with a public `http` address stops at startup until it uses `https`.

## Impact analysis

- Changed: error pages, cookie flags, startup checks and Django log lines.
- Possibly affected: an `https://localhost` address while the dashboard is opened on `http://localhost:5174`; some browsers then drop the `Secure` cookies.
- Risk: a local `.env` that names a public `http` address no longer starts. The error says what to change.
- Recommendation: merge after `configurable-sign-in-origins` and before any public installation.

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-18 | Requester: approved the five recommendations listed in `requirements.md` | Safe when a setting is forgotten; sign-in keeps working locally |

## Rules consulted

- `CLAUDE.md`, `specs/README.md`
- `backend/.ai/backend-conventions.md`, `backend/.ai/testing.md`
