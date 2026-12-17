---
slug: social-sign-in
title: Sign in and sign up with Google and GitHub
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-17 22:58
updated: 2026-12-18 00:07
---

# Tasks — Sign in and sign up with Google and GitHub

## Phase 0 — Probe and gates

- [x] Read applicable rules and reference implementation.
- [x] Record all blocking decisions in `design.md`.
- [x] Record verification baselines.

## Phase 1 — Implement

- [x] Let the shared flow helpers accept a provider that is not tied to a project.
- [x] Add the model, settings, providers, endpoints and audit events.
- [x] Share account creation between password and provider sign-up.
- [x] Remove callback queries from logs and spans.
- [x] Add backend tests with a stand-in for Google and GitHub.
- [x] Wire the buttons, messages and the Profile card; add frontend tests.
- [x] Write the setup guide and update the data inventory.

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Baselines before changes | `auto:test` | Backend 470 tests OK. Frontend 284 of 285: the password generator test failed at random, see below |
| Backend suite | `auto:test` | 496 tests OK; the company sign-in tests pass unchanged |
| Frontend tests and build | `auto:check` | 289 tests OK; `npm run build` OK |
| Codes in logs and telemetry | `auto:test` | Also checked on the running API: the callback query is in neither the server log nor the request span |
| Real Google and GitHub accounts | `manual:ui` | Requester, 2026-12-17: works. Recorded: Google sign-up, sign-in, connect, disconnect and the existing-email refusal; GitHub connect and sign-in. A new account through GitHub is still to be tried |
| Cards and Profile page | `manual:ui` | pending, by the requester |

- [x] Record every automatic command result.
- [x] Confirm the commit trailer uses `Spec: social-sign-in`.

## Found on the way

- The password generator (spec `signup-password-rule`) could by chance include short sequences and
  rate Good instead of Strong, which made its test fail at random. It now draws again until the
  password is Strong.

2026-12-18: checked again against the current code. Every test named in this record exists and passes. Backend 496 tests OK, frontend 289 tests OK, `vue-tsc --noEmit` exit 0.

**Still open:** a new account through GitHub, and the cards on desktop and phone.
