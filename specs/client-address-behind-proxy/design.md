---
slug: client-address-behind-proxy
title: Sign-in limits count each visitor behind a proxy
author: Yasin Serhat Peker
area: backend
status: active
created: 2026-12-18 00:31
updated: 2026-12-18 01:25
---

# Design — Sign-in limits count each visitor behind a proxy

## Approach

**Setting.** `SENTINEL_TRUSTED_PROXIES` is a comma-separated list of addresses or networks, such as
`172.20.0.5` or `10.0.3.0/28`. `config/proxies.py` checks it at startup. Empty means none.

**Finding the address.** `client_address(request)` starts from `REMOTE_ADDR`, the address that
really opened the connection:

1. If it is not a trusted proxy, it is the visitor. The header is not read.
2. If it is, read `X-Forwarded-For` from right to left. The first entry that is not a trusted proxy
   is the visitor.
3. An unreadable entry ends the search, and the last trusted proxy found is counted. If every entry
   is a trusted proxy, the leftmost one is counted.

An IPv4 address written as IPv6 becomes plain IPv4. An IPv6 address becomes its `/64` network. The
three limits hash the result into their cache keys, as today.

**Why a visitor cannot forge it.** Each proxy adds the address it sees on the right. A visitor can
only write entries further left, and the search stops before it reaches them:

| Request | `REMOTE_ADDR` | `X-Forwarded-For` | Counted |
|---|---|---|---|
| Through the proxy | proxy | `visitor` | visitor |
| Through the proxy, forged | proxy | `9.9.9.9, visitor` | visitor |
| Through two trusted proxies | inner proxy | `9.9.9.9, visitor, outer proxy` | visitor |
| Straight to the API, forged | visitor | `9.9.9.9` | visitor |
| No setting, any header | proxy | anything | proxy, shared as today |

**This holds only when** each listed proxy adds to or replaces the header, and no visitor arrives
from a listed address. The second point matters with Docker Desktop: every connection to a
published port appears to come from the Docker network's gateway. If the gateway or the whole Docker
network is listed, anyone who reaches port 8000 can choose their address. The guide will say: list
only the proxy's own address, and keep port 8000 closed to visitors.

**Local use.** Nothing is set, so nothing changes. Setting it on Docker Desktop would not separate
visitors anyway, because the development proxy also sees only the gateway.

**Development proxy.** `xfwd: true` makes Vite add the address. It also adds `X-Forwarded-Proto`,
`-Port` and `-Host`, which Django ignores today. `debug-off-by-default` would read
`X-Forwarded-Proto`. Behind an HTTPS proxy Vite sends `https,http`, and Django uses the first value,
so the two changes fit together; a test belongs to whichever is merged second.

## Blocking decisions

### Data ownership and retention

- Status: `not_applicable: no address is stored; cache keys hold a hash and expire as today`
- Migration required: no

### Authentication and query visibility

- Status: `confirmed`
- Access mode and scope: who can sign in does not change. Public sign-in limits count per visitor when proxies are configured (answers 1, 2 and 4).
- Denial behaviour: the same codes as today. An uncertain address falls back to a shared count, never to no limit.

### Mutation, audit and logging

- Status: `confirmed`
- State-changing paths: none added.
- Audit and safe logging decision: neither the address nor the header is logged or audited. The startup error does not print the value (answer 3).

### Telemetry contract and privacy

- Status: `not_applicable: no telemetry or external request changes`

### Operational safety

- Status: `confirmed`
- Retry/idempotency, fault-injection controls and rollback: a malformed value stops the API (answer 3); correcting it and recreating the service recovers. Emptying the setting restores today's counting. Counts restart once when keys change; at most an hour of counting is lost.

## Probe findings

Measured on 2026-12-18 on the code of `a1aa036`. The API ran with the test settings and the dashboard
image ran the Vite proxy, in disposable containers on their own network. Visitors A, B and C had
different addresses.

| Step | Result |
|---|---|
| A signs up 4 times through the proxy, then B 3 times | A: 201 ×4. B: 201, 429, 429 |
| After the proxy's count is used up, C signs up directly at the API | 201 |
| B signs in with the correct password | 200 |
| A sends 5 wrong passwords for that account, then B the correct one | A: 401 ×5. B: 401 |
| C sends the correct password directly to the API | 200 |
| A starts company sign-in 30 times, then B once | A: allowed. B: `sso_rate_limited` |

What the API receives:

| Request | `REMOTE_ADDR` | `X-Forwarded-For` |
|---|---|---|
| Proxy as it is | proxy | none |
| Proxy as it is, forged header | proxy | the forged value, unchanged |
| Proxy with `xfwd` | proxy | visitor |
| Proxy with `xfwd`, forged header | proxy | `9.9.9.9,visitor` |
| Proxy with `xfwd`, two forged headers | proxy | `9.9.9.9, 8.8.8.8,visitor` |
| `X_Forwarded_For` with underscores | – | dropped |
| From this Mac to the API's published port | Docker gateway | none |
| From this Mac through the proxy's published port, with `xfwd` | proxy | Docker gateway |

From the source:

- `backend/sentinel/views/auth.py:50` and `:211`, `views/sso.py:179` — the only places that read `REMOTE_ADDR`.
- `backend/sentinel/views/social.py:83`, `:96` and `:153` — use the same sign-up and provider limits.
- `docker-compose.yml` — publishes port 8000, so the API is reached with and without a proxy.
- Baseline: 496 backend tests pass, 2 skipped. None covers these limits with different addresses.

## Rejected alternatives

| Option | Why not |
|---|---|
| A number of trusted proxies | Port 5174 has one proxy and port 8000 none. With "1", a direct visitor's forged header is believed |
| Use the leftmost `X-Forwarded-For` entry | The visitor writes it |
| Trust private networks by default | Docker's gateway is private, so visitors would count as a proxy |
| Replace `REMOTE_ADDR` in middleware | Changes the value for all code and hides where it came from |
| A package such as `django-ipware` | A dependency for about 20 lines |
| Use `X-Real-IP` or `Forwarded` as well | More headers to secure; Vite and common proxies support `X-Forwarded-For` |
| Count by cookie or browser | The visitor controls both |

## API and data contract

- Endpoints, fields, response shapes and error codes: unchanged.
- New setting: `SENTINEL_TRUSTED_PROXIES`, empty by default.
- Compatibility: no existing installation has to change anything.

## Impact analysis

- Changed: how visitors are counted, only where the setting is used; IPv6 visitors per `/64` everywhere.
- Possibly affected: people behind one office or mobile address still share a count, as intended today.
- Risk: listing too wide a network lets visitors forge their address. The guide gives a check: send a forged header and see that the limit still applies.
- Trade-off: the shared count also slows one attacker who uses many addresses. With separate counts each address gets five attempts per account. A limit per account is out of scope.
- Recommendation: set it before any public installation.

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-18 | Requester approved the five recommendations in `requirements.md` | Shared counts measured; recognising proxies by address cannot be bypassed on port 8000 |

## Rules consulted

- `CLAUDE.md`, `specs/README.md`
- `backend/.ai/backend-conventions.md`, `backend/.ai/testing.md`
