---
slug: debug-off-by-default
title: Debug pages off by default and Secure cookies on HTTPS
author: Yasin Serhat Peker
area: backend
status: active
verification: full
created: 2026-12-18 00:24
updated: 2026-12-18 01:26
branches: core-development
---

# Debug pages off by default and Secure cookies on HTTPS

## Problem

`DEBUG = True` is fixed in `backend/config/settings.py`, so every installation behaves like a
developer's machine:

- An unknown address shows the list of API routes. An unhandled error shows the traceback, source
  lines and settings to whoever caused it.
- The refresh, session, CSRF and sign-in flow cookies are never marked `Secure`, even on HTTPS,
  because they use `not DEBUG`.

Turning `DEBUG` off alone does not work: `ensure_local_additive_schema` then refuses to run and
the API never starts, and tracebacks disappear from the container log.

## Scope

**In:** `SENTINEL_DEBUG`, off unless set to `true`; `Secure` cookies decided by
`SENTINEL_PUBLIC_URL`; recognising HTTPS behind a proxy; starting the API with debug off; error
tracebacks in the log; tests, `.env.example` and guides.

**Out:** a production web server for the API or the dashboard; sending `http` visitors to `https`
and HSTS, which belong to the proxy; the demo services, which have their own settings; limits that
count by client address behind a proxy.

**Existing behaviour preserved:** the default setup on `http://localhost:5174` and
`http://127.0.0.1:5174` needs no new setting, and sign-in there works over plain HTTP. Internal
callers keep using `http://api:8000`.

**Depends on:** `configurable-sign-in-origins`. On 2026-12-18 it is open as pull
request 111, not yet on `core-development`. Implementation starts after it
is merged there, because both change `settings.py` and this spec extends `config/origins.py`.

## Acceptance criteria

- [x] Without `SENTINEL_DEBUG`, or with any value other than `true`, `DEBUG` is off → `auto:test`
- [x] `SENTINEL_DEBUG=true` with a public `SENTINEL_PUBLIC_URL` stops startup with an error that names the setting → `auto:test`
- [x] A public `http` address stops startup; the error names the setting and does not print its value → `auto:test`
- [x] With an `https` address, the refresh, session, CSRF, single sign-on flow and Google/GitHub flow cookies are `Secure` → `auto:test`
- [x] With a local `http` address, or none, the same cookies are not `Secure`, whatever `SENTINEL_DEBUG` says → `auto:test`
- [x] `X-Forwarded-Proto: https` marks a request as HTTPS only when the configured address is `https` → `auto:test`
- [x] With debug off, an unknown address and an unhandled error show no route, traceback or setting → `auto:test`
- [x] With debug off, an unhandled error is logged with its traceback and request ID → `auto:test`
- [x] `ensure_local_additive_schema` runs with debug off → `auto:test`
- [x] `python manage.py test sentinel --settings=config.test_settings` passes → `auto:test`
- [ ] The Compose stack starts with `.env.example` and the API and dashboard answer (CI `runtime-smoke`) → `auto:check`
- [ ] Sign-in, page reload and sign-out work on `http://localhost:5174` and `http://127.0.0.1:5174` with debug off → `manual:ui`

## Affected areas

| Area | Planned change |
|---|---|
| `backend/config/origins.py` | Says whether cookies must be `Secure`; refuses a public `http` address |
| `backend/config/settings.py` | `DEBUG`, cookie flags, proxy header and the `django` logger |
| `backend/sentinel/views/auth.py`, `sso.py`, `social.py` | Four cookies read `SESSION_COOKIE_SECURE` instead of `DEBUG` |
| `backend/sentinel/management/commands/` | `ensure_local_additive_schema` no longer needs debug; its `README.md` row |
| `docker-compose.yml`, `.env.example` | `SENTINEL_DEBUG` for `api` only |
| `backend/sentinel/tests/`, `backend/config/test_settings.py` | New tests; address cases in `test_origins.py` that use public `http`; Django log lines quiet in tests |
| `docs/guides/` | `local-dashboard.md`: debug setting and running behind HTTPS; `sso.md`, `social-sign-in.md`, `notifications.md`: a public address must be `https`; `README.md`; `specs/current/accounts-and-sign-in.md` |

`backend/entrypoint.sh` needs no change.

## Open questions

None. The requester approved all five recommendations on 2026-12-18:

1. Debug is an explicit `SENTINEL_DEBUG`, off by default, also locally.
2. A public `http` address stops startup.
3. Django trusts `X-Forwarded-Proto` when the address is `https`; the proxy must overwrite it.
4. `ensure_local_additive_schema` runs without debug.
5. The API keeps `runserver` for now. A production server for the API and the dashboard gets its own spec.
