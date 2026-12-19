---
slug: two-step-verification
title: Two-step verification with an authenticator app
author: Yasin Serhat Peker
area: backend
status: draft
created: 2026-12-19 12:30
updated: 2026-12-19 13:40
---

# Implementation Plan: Two-step verification with an authenticator app

**Date**: 2026-12-19 | **Spec**: [spec.md](./spec.md)

## Summary

Add a second step, a code from an authenticator app (time-based, 6 digits, 30 seconds), to
password, Google and GitHub sign-in. Company sign-in stays exempt. A person turns it on from
their profile and gets 10 one-time recovery codes. A project owner can require it, and the
superuser can turn it off with an audited server command. Codes are computed in our own code
with `hmac` and checked against the RFC 6238 vectors. The key is encrypted with a new
`SENTINEL_TWO_STEP_KEY`. A short challenge kept in the cache sits between the first step and
the session, and the session records `amr: ["…", "otp"]`. Details are in
[research.md](./research.md), [data-model.md](./data-model.md) and
[contracts/api.md](./contracts/api.md).

## Technical Context

**Language/Version**: Python 3.13 (Django 5.2, DRF 3.16, simplejwt 5.5); TypeScript with Vue 3.

**Primary Dependencies**:
- `cryptography`, already present, for Fernet.
- `segno` (new, pure Python, BSD) for the QR code as SVG.
- No new frontend dependency.

**Storage**: PostgreSQL. There are two new tables and one new project field. Challenges are kept in the Redis cache.

**Testing**: Django `manage.py test` in the api container, and Vitest with vue-tsc for the dashboard.

**Target Platform**: The local Docker stack (api, worker, frontend). A hosted install behind HTTPS uses the same code.

**Project Type**: A web service with a single-page dashboard.

**Performance Goals**: One extra request at sign-in; a code check takes well under 50 ms.

**Constraints**:
- No secret, code, recovery code or setup link appears in logs, audit entries, telemetry or errors.
- No migration file enters the codebase or GitHub.

**Scale/Scope**: About 10 endpoints or changes on the backend and 4 screens or cards on the frontend.

## Constitution Check

| Rule | Result |
|---|---|
| I. Spec before work | Pass: this spec, status `draft`. |
| II. Approval stop | Pass: no application code before approval. |
| III. Blocking decisions | All five are recorded below; none is `pending`. |
| IV. Explicit scope; advisory analysis | Pass. The project rule is checked per project in `resolve_workspace`; no analysis change. |
| V. No customer code, minimal data | Pass: only an encrypted key, hashes and timestamps are stored. |
| Security constraints | Pass: the key lives in the environment, nothing secret is logged, no migration file enters the codebase, and fault injection is untouched. |
| Git | Branch `feature/two-step-verification` from `core-development`; small commits with `Spec: two-step-verification`. |

Re-checked after the design (Phase 1): no violation; Complexity Tracking stays empty.

## Blocking decisions

### Data ownership and retention

- Status: `confirmed`
- Scope, source and retention/deletion behaviour:
  - `TwoStepDevice`, one per user, holds the encrypted key, `confirmed_at`, `last_used_step` and `created_at`.
  - `RecoveryCode` holds a SHA-256 hash and `used_at`.
  - Both are deleted when two-step verification is turned off or reset, and with the user.
  - `Workspace.require_two_step` is a boolean, default `false`.
  - The cache holds challenges and setup flows for at most 5 minutes.
- Migration required: yes. Two tables and one field. Generated inside the local api container (the `local_migrations` volume), never in the source tree, never committed or pushed.

### Authentication and query visibility

- Status: `confirmed`
- Access mode and scope:
  - The first step (password, Google, GitHub) is unchanged.
  - With a confirmed device it ends in a challenge instead of a session, and only the code step issues the session.
  - Account endpoints act on the signed-in person's own account and are not project-scoped, so setup stays reachable under a project rule.
  - The project rule is set by the owner only.
  - Company sign-in sessions and the superuser are never asked.
- Denial behaviour:
  - Wrong code: `401 two_step_invalid`.
  - Expired or used-up challenge: `401 two_step_expired`.
  - A project that requires it, for a session without `otp`: `403 two_step_setup_required`.
  - Turning off or renewing with a wrong password or code: `400 two_step_invalid`.
  - A passwordless account whose sign-in is older than 5 minutes: `403 reauthentication_required`.
  - A correct password does lead to the code step, which reveals the password was right. The existing lockout (5 failures per address and identifier for 15 minutes) and the 5 attempts per challenge limit guessing.

### Mutation, audit and logging

- Status: `confirmed`
- State-changing paths:
  - setup, confirm, verify (code or recovery code), disable and renew;
  - the project rule;
  - `reset_two_step`.
- Audit and safe logging decision:
  - Actions: `account.two_step_enabled`, `account.two_step_disabled`, `account.two_step_failed`, `account.recovery_code_used`, `account.recovery_codes_renewed`, `account.two_step_reset` and `workspace.two_step_required_changed`.
  - Summaries hold at most `method` (`totp` or `recovery`), `remaining` (recovery codes left) and `required` (true or false).
  - The verify request body and the setup response are never logged.

### Telemetry contract and privacy

- Status: `not_applicable: no telemetry schema, ingestion or external egress change; the new endpoints carry no secret in their path or query`

### Operational safety

- Status: `confirmed`
- Retry/idempotency, fault-injection controls and rollback:
  - A challenge, a time step and a recovery code are each accepted once. `last_used_step` is updated under a row lock.
  - Without `SENTINEL_TWO_STEP_KEY`, setup answers `two_step_unavailable`, and accounts already enabled cannot finish the code step. The guide says to set the key before anyone turns the feature on.
  - `reset_two_step <username>` restores access.
  - Rollback: turn the project rules off, and run `reset_two_step` for enabled accounts before removing the code. Fault injection is unaffected.

## Rules consulted

- `CLAUDE.md`, `.specify/memory/constitution.md`
- `backend/.ai/backend-conventions.md`, `drf-viewsets.md`, `queryset-authorization.md`, `basemodel-audit.md`, `testing.md`
- `frontend/.ai/project-conventions.md`, `frontend-ai-rules.md`
- `specs/current/accounts-and-sign-in.md`, `specs/enterprise-readiness/` item 8

## Probe findings

- `backend/sentinel/views/auth.py`:
  - `LoginView` checks the lockout key, authenticates, audits `account.signed_in` and issues the refresh cookie.
  - `start_session()` is the one-day session shared with provider sign-in.
  - `RefreshView` re-creates the token with `RefreshToken.for_user` and keeps only the SSO claims, so `amr` must be copied on refresh.
- `backend/sentinel/views/social.py`: the Google and GitHub callback ends in `start_session(_redirect(target), user)`. It is a browser redirect, so the code step has to be a redirect to `/login` with the challenge in the URL fragment, which the server never sees.
- `backend/sentinel/workspaces/resolution.py`: `sso_blocks()` reads `auth_method` and `sso_workspace` from the token claims. A `two_step_blocks()` check of the same shape fits next to it.
- `backend/config/settings.py`: `SSO_KEY` and `NOTIFICATION_KEY` are Fernet keys from the environment, comma-separated for rotation; `TWO_STEP_KEY` follows the same pattern.
- `backend/requirements.txt`: `cryptography` is present; `segno` is not.
- `frontend/src/router/index.ts`:
  - `/profil` holds account-level settings (Google and GitHub connections), so the "Hesap güvenliği" card goes there.
  - `/ayarlar` holds project settings, so the project rule goes there.

## Affected areas

| Area | Planned change |
|---|---|
| `backend/sentinel/models/identity.py`, `models/workspaces.py` | `TwoStepDevice`, `RecoveryCode`, `Workspace.require_two_step` |
| `backend/sentinel/auth/two_step.py` (new) | TOTP, key encryption, recovery codes, challenges, QR as SVG |
| `backend/sentinel/views/auth.py` | Login challenge; `amr` and `auth_time` kept on refresh |
| `backend/sentinel/views/social.py` | Challenge redirect after Google or GitHub |
| `backend/sentinel/views/two_step.py` (new), `urls.py` | Verify, status, setup, confirm, disable, renew; project rule endpoint |
| `backend/sentinel/workspaces/resolution.py` | `two_step_blocks()` |
| `backend/sentinel/management/commands/reset_two_step.py` (new) | Superuser reset, audited |
| `backend/config/settings.py`, `.env.example`, `docker-compose.yml`, `requirements.txt` | `SENTINEL_TWO_STEP_KEY`, `segno` |
| `frontend/src/views/LoginView.vue` | Code step and recovery code link |
| `frontend/src/views/ProfileView.vue` | "Hesap güvenliği" card |
| `frontend/src/views/SettingsView.vue` | Owner's "require two-step verification" switch |
| `frontend/src/views/TwoStepSetupView.vue` (new), router | Forced setup at `/iki-adimli-dogrulama` |
| `docs/security/data-inventory.md`, `docs/guides/two-step.md` (new), `specs/current/accounts-and-sign-in.md` | New tables, key, guide, current state |

## API and data contract

- Endpoint(s): see [contracts/api.md](./contracts/api.md).
- Event/schema fields: no telemetry change. Session tokens gain `amr` (list) and `auth_time` (Unix seconds).
- Query parameters and response shape:
  - `POST /api/auth/v1/login/` may answer `200 {"two_step_required": true, "challenge": "…"}` with no cookie.
  - The provider callback may redirect to `/login#two-step=<challenge>`.
- Compatibility: accounts without two-step verification get exactly today's answers. Old tokens without `amr` are treated as having no second step.

## Impact analysis

- Changed: password, Google and GitHub sign-in for enabled accounts; token claims; projects that require it.
- Possibly affected:
  - refresh and sign-out;
  - invitation links that survive sign-in, so the `next` and invitation targets must survive the code step;
  - the sign-in limits;
  - `sso_blocks`.
- Risk:
  - a lock-out from a missing key or a lost phone, covered by the guide and `reset_two_step`;
  - a regression for accounts without two-step verification, covered by AC-008.
- Recommendation: build it behind no flag, but in story order (P1 first), with the regression tests written before the login change.

## Project Structure

### Documentation (this feature)

```text
specs/two-step-verification/
├── spec.md
├── plan.md              # this file
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/api.md
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
backend/
├── config/settings.py
├── requirements.txt
└── sentinel/
    ├── auth/two_step.py                     # new
    ├── management/commands/reset_two_step.py # new
    ├── models/identity.py, workspaces.py
    ├── views/auth.py, social.py, two_step.py # two_step.py new
    ├── workspaces/resolution.py
    ├── urls.py
    └── tests/auth/test_two_step.py          # new
frontend/
├── src/views/LoginView.vue, ProfileView.vue, SettingsView.vue, TwoStepSetupView.vue
├── src/router/index.ts
└── tests/views/two-step.test.ts             # new
docs/security/data-inventory.md, docs/guides/two-step.md
```

**Structure Decision**: Use the existing web-application layout. The backend logic lives in one new `auth/two_step.py` module with thin views. On the frontend, the profile card, the settings switch, the forced setup screen and the login step all use the existing API client.

## Rejected alternatives

| Option | Why not |
|---|---|
| SMS or email codes | SIM-swap risk; needs a sender service |
| Passkeys first | A larger change (WebAuthn ceremonies, browser support); a later item |
| Trust a device for 30 days | A long-lived bypass and another stored token |
| `pyotp` | The algorithm is about 20 lines; our code plus the RFC vectors avoids a dependency |
| QR drawn in the browser | Needs a frontend package; the SVG from `segno` keeps the key off any third-party script |
| Challenge in a cookie or the redirect query | A query string reaches server logs; the URL fragment does not, and a cookie would widen the CSRF surface |
| Provider re-sign-in flow for passwordless accounts | A second provider round trip; an `auth_time` within 5 minutes gives the same assurance with the existing sign-in |

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-11 | TOTP for password accounts; company sign-in relies on the provider's MFA | Roadmap decision in `enterprise-readiness` |
| 2026-12-19 | Google and GitHub sign-in also ask for the code; the project rule is included; the superuser resets with a server command | Requester's answers, recorded in the spec's Clarifications |
| 2026-12-19 | A passwordless account turns it off or renews codes with a current code and a sign-in from the last 5 minutes | No password to ask for; `auth_time` avoids a second provider flow |
| 2026-12-19 | The account card moves to Profile; the project rule stays in Settings | Profile already holds account connections since `social-sign-in` |

## Complexity Tracking

No constitution violation.
