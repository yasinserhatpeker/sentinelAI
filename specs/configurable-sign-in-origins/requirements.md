---
slug: configurable-sign-in-origins
title: Sign-in accepts the configured dashboard address
author: Yasin Serhat Peker
area: backend
status: active
verification: full
created: 2026-12-18 00:12
updated: 2026-12-18 00:19
branches: core-development
---

# Sign-in accepts the configured dashboard address

## Problem

Sign-in, sign-up, refresh, sign-out and the start of Google or GitHub sign-in work only when the
browser is on `http://localhost:5174` or `http://127.0.0.1:5174`. Both addresses are fixed in
code, in two places. An installation on any other address refuses every one of these requests with
403, even when `SENTINEL_PUBLIC_URL` is set correctly.

## Scope

**In:** one list of allowed origins, built from `SENTINEL_PUBLIC_URL`; the two local addresses in
local development only; a clear failure for a bad value; tests, `.env.example` and guides. The
accepted host name follows the same setting.

**Out:** `DEBUG`, which is fixed to `True` (so cookies are not marked `Secure`); HTTPS behind a
proxy; a production web server for the dashboard; more than one public address.

**Existing behaviour preserved:** `Sec-Fetch-Site: cross-site` is refused. The CSRF token is
required. A request without an `Origin` header is judged by the CSRF token, as today. The default
setup on port 5174 works without any change.

## Acceptance criteria

- [x] Sign-in, sign-up, refresh, sign-out and provider start accept the configured address → `auto:test`
- [x] With a local `SENTINEL_PUBLIC_URL`, or none, both local addresses on port 5174 are accepted → `auto:test`
- [x] With a public `SENTINEL_PUBLIC_URL`, the local addresses are refused → `auto:test`
- [x] An unknown origin, `null`, another port, another scheme and a subdomain are refused → `auto:test`
- [x] `Sec-Fetch-Site: cross-site` is refused even from the configured address → `auto:test`
- [x] An empty or malformed `SENTINEL_PUBLIC_URL` stops startup; the error names the setting and does not print its value → `auto:test`
- [x] The origin check and Django's CSRF check read the same setting; no address is fixed in `views/auth.py` → `auto:test`
- [x] A request with the public host name is accepted and an unknown host name is refused → `auto:test`
- [x] `python manage.py test sentinel --settings=config.test_settings` passes → `auto:test`
- [ ] With `SENTINEL_PUBLIC_URL=http://localhost:5180` and a dev server that does not rewrite `Origin`, sign-in works on port 5180 → `manual:ui`

## Affected areas

| Area | Planned change |
|---|---|
| `backend/config/origins.py` | New: checks the address and builds the list |
| `backend/config/settings.py` | `CSRF_TRUSTED_ORIGINS` comes from `PUBLIC_URL`; so does the public host in `ALLOWED_HOSTS` |
| `backend/sentinel/views/auth.py` | `_assert_same_site` reads `settings.CSRF_TRUSTED_ORIGINS` |
| `backend/sentinel/tests/auth/` | New tests |
| `.env.example`, `docs/guides/` | `sso.md`, `social-sign-in.md`, `notifications.md`, `local-dashboard.md`: what the setting now controls |
| `specs/current/accounts-and-sign-in.md` | Known limits, once pull request 110 brings the page to `core-development` |

## Open questions

None. The requester decided on 2026-12-18:

1. The accepted host name follows `SENTINEL_PUBLIC_URL` as well.
2. Local development means that `SENTINEL_PUBLIC_URL` is itself a local address (`localhost`,
   `127.0.0.1` or `[::1]`).
3. An empty or malformed value stops startup with a clear error.
