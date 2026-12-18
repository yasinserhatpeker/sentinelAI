---
slug: debug-off-by-default
title: Debug pages off by default and Secure cookies on HTTPS
author: Yasin Serhat Peker
area: backend
status: active
created: 2026-12-18 00:24
updated: 2026-12-18 01:26
---

# Tasks — Debug pages off by default and Secure cookies on HTTPS

## Phase 0 — Probe and gates

- [x] Read applicable rules and the code that uses `DEBUG`.
- [x] Measure error pages, logs and startup with debug on and off.
- [x] Get answers to the five open questions and confirm the pending decisions in `design.md`.
- [x] `configurable-sign-in-origins` is on `core-development` (pull request 111, `13ccb12`); this branch starts there.
- [x] Run the backend tests before any change: 510 passed, 2 skipped on 2026-12-18, on `1d0d7c8` (pull request 111), in a disposable container.

## Phase 1 — Implement

The changes are made and tested. A box is ticked when its commit exists. Debug is turned off last, so
the API starts after every commit.

- [x] `docs: add the spec for debug off by default` — spec and `INDEX.md`
- [x] `fix: mark cookies Secure when the dashboard address is https` — `origins.py` refuses a public `http` address; cookie flags and the proxy header in `settings.py`; four cookies in `views/`; `test_origins.py`, `test_sso.py`, `test_social.py`
- [x] `fix: keep error tracebacks in the log without debug` — `django` logger in `settings.py`, quiet in `test_settings.py`
- [x] `fix: let the schema repair run without debug` — command, its `README.md` row and test
- [x] `fix: turn debug off unless SENTINEL_DEBUG is set` — `settings.py`, `docker-compose.yml`, `.env.example`, `test_debug_and_cookies.py`
- [x] `docs: explain the debug setting and running behind HTTPS` — guides, `README.md`, `specs/current/accounts-and-sign-in.md`, this spec

## Phase 2 — Verification record

All automatic runs on 2026-12-18 in a disposable container from the local API image, without network, with `.env.example`.

| Criterion | Tag | Evidence |
|---|---|---|
| Debug off unless `true` | `auto:test` | `SettingsTests.test_debug_is_off_unless_set_to_true` passed |
| Debug on a public address stops startup | `auto:test` | `SettingsTests.test_debug_on_a_public_address_stops_startup` passed |
| Public `http` stops startup, value not shown | `auto:test` | `test_a_public_http_address_stops_startup_without_showing_it`, `PublicAddressTests.test_a_public_address_must_be_https` passed |
| Cookies `Secure` on `https` | `auto:test` | `CookieTests`, `test_sso.CookieFlagTests`, `test_social.CookieFlagTests`, `SettingsTests.test_https_makes_cookies_secure_and_trusts_the_proxy_header` passed |
| Cookies not `Secure` on local `http`, whatever debug says | `auto:test` | `SettingsTests.test_local_http_keeps_cookies_usable_whatever_debug_says`, `CookieTests.test_debug_no_longer_decides` passed |
| `X-Forwarded-Proto` only on `https` | `auto:test` | `ProxyHeaderTests`, `SettingsTests.test_https_makes_cookies_secure_and_trusts_the_proxy_header` passed |
| No routes, traceback or setting on error pages | `auto:test` | `ErrorPageTests` passed; `runserver` with debug off: `/api/nope/` 404, 179 bytes (22,927 with `SENTINEL_DEBUG=true`) |
| Traceback and request ID in the log | `auto:test` | `ErrorPageTests.test_an_error_is_logged_with_its_traceback_and_request_id` passed |
| Schema repair without debug | `auto:test` | `LocalSchemaCommandTests` passed; the command printed `local_additive_schema_already_current` with `DEBUG False` |
| Backend tests | `auto:test` | `python manage.py test sentinel --settings=config.test_settings`: 525 passed, 2 skipped |
| Compose stack starts with `.env.example` | `auto:check` | `docker compose --env-file .env.example config --quiet` passed. Starting the stack is left to CI `runtime-smoke`: the shared local stack runs an evaluation until about 2026-12-20 |
| Sign-in on both local addresses with debug off | `manual:ui` | Not tested yet; done by the requester after the evaluation run |

- [ ] CI `runtime-smoke` passes on the pull request.
- [ ] Sign-in, page reload and sign-out on both local addresses (`manual:ui`).
- [x] Confirm the commit trailer uses `Spec: debug-off-by-default`.
