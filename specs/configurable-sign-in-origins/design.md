---
slug: configurable-sign-in-origins
title: Sign-in accepts the configured dashboard address
author: Yasin Serhat Peker
area: backend
status: active
created: 2026-12-18 00:12
updated: 2026-12-18 00:18
---

# Design — Sign-in accepts the configured dashboard address

## Approach

`backend/config/origins.py` gets a small function that takes the value of `SENTINEL_PUBLIC_URL` and
returns the allowed origins. `settings.py` stores the result in `CSRF_TRUSTED_ORIGINS`. Django's
CSRF check already reads that setting, and `_assert_same_site` will read it too, so there is one
list and no new setting.

| `SENTINEL_PUBLIC_URL` | Allowed origins |
|---|---|
| Not set | `http://localhost:5174`, `http://127.0.0.1:5174` |
| `http://localhost:5180` | That address and the two above |
| `https://sentinel.example` | Only that address |
| Empty or malformed | None: startup stops |

**A valid value** is `http` or `https`, a host name and an optional port. A final `/` is allowed, as
today. A path, query, fragment, user name, password, `*`, space or non-ASCII character is
malformed. A path is refused because the sign-in cookies are limited to `/api/auth/`, so sign-in
under a path cannot work. An international domain is written in its `xn--` form, which is what
browsers send.

**Comparison** is exact. The list holds the form a browser sends: small letters, without port 443
for `https` or 80 for `http`. `PUBLIC_URL` itself is not rewritten, because provider callback
addresses must match it exactly.

**Empty value.** Docker Compose replaces an empty value with the default, so the error appears only
when the API is started another way.

**Host name.** The host of `SENTINEL_PUBLIC_URL` is added to the present
`ALLOWED_HOSTS`. The present entries stay: the health check and the dev proxy use them.

## Blocking decisions

### Data ownership and retention

- Status: `not_applicable: no data is stored, changed or deleted`
- Migration required: no

### Authentication and query visibility

- Status: `confirmed`
- Access mode and scope: public authentication endpoints accept browser requests only from the configured address, plus the two local addresses when that address is local.
- Denial behaviour: 403 as today for an unknown origin or `cross-site`. A bad setting stops startup.

### Mutation, audit and logging

- Status: `not_applicable: no new state change or audit event; the startup error names the setting without its value`

### Telemetry contract and privacy

- Status: `not_applicable: no telemetry or external request changes`

### Operational safety

- Status: `confirmed`
- Retry/idempotency, fault-injection controls and rollback: the API and the workers load the same settings, so a malformed value stops all that receive it. Correcting the value and recreating the services recovers. Reverting the change restores the fixed addresses; no data is involved.

## Probe findings

Measured on 2026-12-18 on `a1aa036`, in a disposable container with the test settings:

- `Origin: http://localhost:5180` through the dev proxy's host `api:8000` → sign-in 403.
- The same with `CSRF_TRUSTED_ORIGINS` changed alone → still 403, so both places must change.
- `Host: sentinel.example` → 400 at `/api/auth/csrf/`, before any origin check.

From the source:

- `backend/sentinel/views/auth.py`, `_assert_same_site` — used by sign-in, refresh, sign-out, sign-up and, in `views/social.py`, the start of Google or GitHub sign-in.
- `backend/config/settings.py` — `DEBUG = True` and `ALLOWED_HOSTS` are fixed; `PUBLIC_URL` is already read from the environment.
- `frontend/vite.config.ts` — `changeOrigin` rewrites `Host`, not `Origin`, so it needs no change.
- `docker-compose.yml` — `api` and `worker` receive `SENTINEL_PUBLIC_URL`; `beat` uses the default. No change needed.
- Django accepts `*` patterns in `CSRF_TRUSTED_ORIGINS`, so a `*` in the value must be refused.

## Rejected alternatives

| Option | Why not |
|---|---|
| A separate list setting for allowed origins | A second value that can disagree with `SENTINEL_PUBLIC_URL`; one public address is enough today |
| Use `DEBUG` to decide what is local | It is always `True`, so every installation would accept the local addresses |
| Compare `Origin` with the request's `Host` | The dev proxy rewrites `Host`, and it would trust a header instead of configuration |
| Remove `_assert_same_site` and rely on Django | It also refuses `Sec-Fetch-Site: cross-site` |

## API and data contract

- Endpoints, fields and response shapes: unchanged.
- Compatibility: an installation that sets a public `SENTINEL_PUBLIC_URL` but is opened at `localhost:5174` can no longer sign in there. A value with a path stops startup.

## Impact analysis

- Changed: which addresses can sign in.
- Possibly affected: local setups whose `.env` names a public or tunnel address; they must open that address.
- Risk: a wrong value locks people out. The startup error and the guides reduce this.
- Recommendation: handle `DEBUG` separately before any public installation.

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-18 | Requester: origins follow `SENTINEL_PUBLIC_URL`, plus the local addresses in local development only, from one shared setting | Any other address refuses every sign-in |
| 2026-12-18 | Requester: keep the `cross-site` refusal and refuse unknown origins | Fail closed |
| 2026-12-18 | Requester: the accepted host follows the setting; "local" means the setting is a local address; a bad value stops startup | Approved as recommended |

## Rules consulted

- `CLAUDE.md`, `specs/README.md`
- `backend/.ai/backend-conventions.md`, `backend/.ai/testing.md`
