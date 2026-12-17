---
slug: configurable-sign-in-origins
title: Sign-in accepts the configured dashboard address
author: Yasin Serhat Peker
area: backend
status: active
created: 2026-12-18 00:12
updated: 2026-12-18 00:19
---

# Tasks — Sign-in accepts the configured dashboard address

## Phase 0 — Probe and gates

- [x] Read applicable rules and reference implementation.
- [x] Record verification baselines: 496 tests pass, 2 skipped, on `a1aa036` (2026-12-18).
- [x] Requester answers the open questions and confirms the pending decisions (2026-12-18).

## Phase 1 — Implement

- [x] Add the function that checks the address and builds the list, with its tests.
- [x] Use it in `settings.py` and read the setting in `_assert_same_site`, with endpoint tests.
- [x] Add the public host name to `ALLOWED_HOSTS`, with tests.
- [x] Update `.env.example` and the four guides.
- [ ] Update `specs/current/accounts-and-sign-in.md` once it is on `core-development`.

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Configured address accepted on every endpoint | `auto:test` | `SignInOriginTests.test_every_endpoint_accepts_the_configured_address`, 2026-12-18 |
| Local addresses accepted for a local setting, refused for a public one | `auto:test` | `test_local_addresses_work_only_for_a_local_installation`, `SettingsTests`, 2026-12-18 |
| Unknown and similar origins refused | `auto:test` | `test_every_endpoint_refuses_an_unknown_address`, `test_close_but_different_addresses_are_refused`, 2026-12-18 |
| `cross-site` refused | `auto:test` | `test_a_cross_site_request_is_refused_even_from_the_configured_address`, 2026-12-18 |
| Empty or malformed value stops startup without showing it | `auto:test` | `PublicAddressTests`, and `SettingsTests`, which loads the real settings in a new process, 2026-12-18 |
| One shared setting | `auto:test` | `SignInOriginTests` overrides the settings and both checks follow; before the change the view still answered 403 with `CSRF_TRUSTED_ORIGINS` overridden, 2026-12-18 |
| Public host name accepted, unknown one refused | `auto:test` | `test_the_public_host_name_is_accepted_and_an_unknown_one_is_not`, 2026-12-18 |
| Full backend suite | `auto:test` | `python manage.py test sentinel --settings=config.test_settings`: 510 run, 2 skipped, OK, 2026-12-18 |
| Port other than 5174 without an `Origin` rewrite | `manual:ui` | Pending in a browser. With `curl` through the committed `vite.config.ts` on 2026-12-18: setting `http://localhost:5190` gave 200 from its own address and from `127.0.0.1:5174`, 403 from `localhost:5191` and an unknown address; setting `https://sentinel.example` gave 200 from its own address and 403 from `localhost:5174` |

The named tests are in `sentinel/tests/auth/test_origins.py`.

- [x] Record every automatic command result.
- [ ] Confirm the commit trailer uses `Spec: configurable-sign-in-origins`.
