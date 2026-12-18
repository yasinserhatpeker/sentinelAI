---
slug: client-address-behind-proxy
title: Sign-in limits count each visitor behind a proxy
author: Yasin Serhat Peker
area: backend
status: active
verification: full
created: 2026-12-18 00:31
updated: 2026-12-18 01:25
branches: core-development
---

# Sign-in limits count each visitor behind a proxy

## Problem

Three limits count by `REMOTE_ADDR`. The dashboard reaches the API through a proxy, so that is the
proxy's address and all visitors share one count. Measured through the Vite proxy with two
visitors at different addresses (details in `design.md`):

- **Sign-up, 5 an hour:** after four sign-ups by visitor A, visitor B could create one account.
- **Failed sign-ins, 5 in 15 minutes:** after five wrong passwords by A, B was refused with the
  correct password for the same account. Anyone who knows an email address can lock its owner out.
- **Company, Google and GitHub sign-in, 30 a minute:** after 30 requests by A, B's first was refused.

## Scope

**In:** one function that finds the visitor's address; a setting that names the trusted proxies;
the three limits using it; the development proxy passing the address on; tests, `.env.example`,
`docker-compose.yml` and guides.

**Out:** the limit values; counting safely when requests arrive at the same moment (the counters
read and then write); a limit per account across all addresses; closing port 8000; a production
web server; storing or logging addresses; HTTPS detection, which is in `debug-off-by-default`.

**Existing behaviour preserved:** without the new setting, the API counts exactly as today for
IPv4. Sign-in on `http://localhost:5174` needs no change. Error codes and limits stay the same.

**Order:** `configurable-sign-in-origins` is merged (pull request 111); this branch starts from
it. `debug-off-by-default` is a draft that edits the same files, so whichever comes later updates
its branch first.

## Acceptance criteria

- [x] Behind a trusted proxy, two visitors have separate sign-up, failed sign-in and provider sign-in counts → `auto:test`
- [x] Behind a trusted proxy, a visitor who sends a different forged `X-Forwarded-For` each time still reaches each of the three limits → `auto:test`
- [x] A direct request from an address that is not trusted has its `X-Forwarded-For` ignored → `auto:test`
- [x] Without the setting, the header is ignored and `REMOTE_ADDR` is counted → `auto:test`
- [x] Two trusted proxies in a row give the visitor's address; an unreadable entry stops the search at the last trusted proxy → `auto:test`
- [x] IPv6 addresses in one `/64` share a count, and an IPv4 address written as IPv6 counts as that IPv4 address → `auto:test`
- [x] A malformed entry, or one that trusts every address, stops startup; the error names the setting and does not print its value → `auto:test`
- [x] No limit reads `REMOTE_ADDR` itself; only the new function does → `auto:check`
- [x] Through the real development proxy with the setting on, the measurement in `design.md` gives two visitors separate counts and a forged header changes nothing → `auto:check`
- [x] `python manage.py test sentinel --settings=config.test_settings` passes → `auto:test`
- [x] The frontend type check and build pass → `auto:check`
- [ ] Sign-in, sign-up and sign-out work on `http://localhost:5174` with no new setting → `manual:ui`

## Affected areas

| Area | Planned change |
|---|---|
| `backend/config/proxies.py` | New: reads and checks the list of trusted proxies |
| `backend/config/settings.py` | `TRUSTED_PROXIES` from `SENTINEL_TRUSTED_PROXIES` |
| `backend/sentinel/common/client_address.py` | New: the visitor's address for a request |
| `backend/sentinel/views/auth.py`, `sso.py` | The three limits use it; `social.py` follows because it calls the same functions |
| `frontend/vite.config.ts` | The `/api` proxy adds the visitor's address (`xfwd`) |
| `docker-compose.yml`, `.env.example` | `SENTINEL_TRUSTED_PROXIES` for `api` only, empty by default |
| `backend/sentinel/tests/auth/` | New tests |
| `docs/guides/local-dashboard.md`, `README.md` | What to set behind a proxy, what to check, and the setting's row |
| `specs/current/accounts-and-sign-in.md` | What "address" means for the limits, and the new setting |

## Open questions

None. The requester approved the five recommendations on 2026-12-18:

1. Proxies are recognised by address, in `SENTINEL_TRUSTED_PROXIES`.
2. Without the setting the API counts as today, and the guide says so.
3. A malformed value, or one that trusts every address, stops startup.
4. IPv6 visitors are counted per `/64` network.
5. The development proxy adds the visitor's address.
