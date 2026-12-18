---
slug: client-address-behind-proxy
title: Sign-in limits count each visitor behind a proxy
author: Yasin Serhat Peker
area: backend
status: active
created: 2026-12-18 00:31
updated: 2026-12-18 01:25
---

# Tasks — Sign-in limits count each visitor behind a proxy

## Phase 0 — Probe and gates

- [x] Read applicable rules and the present limits.
- [x] Confirm the shared counts through a proxy.
- [x] Record the test baseline: 496 backend tests pass, 2 skipped (2026-12-18).
- [x] Record the requester's answers and confirm the blocking decisions in `design.md`.

## Phase 1 — Implement

- [x] Read and check `SENTINEL_TRUSTED_PROXIES`, with tests.
- [x] Add `client_address`, with tests for forged headers.
- [x] Use it in the three limits, with tests through the endpoints.
- [x] Let the development proxy add the visitor's address.
- [x] Pass the setting in Compose; update `.env.example`, the guides and
  `specs/current/accounts-and-sign-in.md`.
- [x] Repeat the measurement through the real proxy with the setting on.
- [ ] Show the diff and the proposed commits; commit only after approval.

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Separate counts behind a trusted proxy | `auto:test` | `test_sign_in_limits.py`: three tests; they fail with the old views and pass now (2026-12-18) |
| Forged header still reaches each limit | `auto:test` | `test_sign_in_limits.py`: forged sign-up through the proxy and directly, forged sign-in, forged provider sign-in |
| Direct request: header ignored | `auto:test` | `test_client_address.py`: `test_a_direct_request_from_an_untrusted_address_has_its_header_ignored` |
| Without the setting, as today | `auto:test` | `test_without_the_setting_the_header_is_ignored`, `test_without_the_setting_visitors_behind_a_proxy_share_one_count` |
| Two proxies; unreadable entry | `auto:test` | `test_two_trusted_proxies_in_a_row`, `test_an_unreadable_entry_stops_at_the_last_trusted_proxy` |
| IPv6 `/64`; IPv4 written as IPv6 | `auto:test` | `test_ipv6_counts_per_64_and_mapped_ipv4_as_ipv4` |
| Bad value stops startup, value not printed | `auto:test` | `test_malformed_or_trust_everything_is_refused_without_printing_the_value`, `test_a_bad_setting_stops_startup` |
| Only the new function reads `REMOTE_ADDR` | `auto:check` | `grep -rn REMOTE_ADDR backend/sentinel`, tests left out: only `common/client_address.py` |
| Real development proxy | `auto:check` | Disposable containers, the API with `SENTINEL_TRUSTED_PROXIES` set to the proxy. Sign-up: A, forging a new address each time, 201 ×5 then 429; B 201 ×3. Directly at the API, forging each time: 201 ×5 then 429. Sign-in: A 401 ×5 wrong, 401 right; B 200. Provider: A allowed ×30 then `sso_rate_limited`; B allowed (2026-12-18) |
| Backend tests | `auto:test` | `python manage.py test sentinel --settings=config.test_settings`: 530 tests, OK, 2 skipped (2026-12-18) |
| Frontend type check and build | `auto:check` | `npm run build`: passes. `npm test`: 288 pass, 1 fails; the same test fails on `core-development` without this change (landing claim versus `docs/guides/sso.md`) |
| Local sign-in on port 5174 | `manual:ui` | Pending: the shared stack cannot be rebuilt during the evaluation run, until about 2026-12-20 |

- [x] Record every automatic command result.
- [ ] Confirm the commit trailer uses `Spec: client-address-behind-proxy`.
