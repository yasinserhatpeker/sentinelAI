---
slug: signup-password-rule
title: Sign-up password — new rule, password generator and strength meter
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-17 20:20
updated: 2026-12-17 22:45
---

# Tasks — Sign-up password — new rule, password generator and strength meter

## Phase 0 — Probe and gates

- [x] Read applicable rules and reference implementation.
- [x] Record all blocking decisions in `design.md`.
- [x] Record verification baselines.

## Phase 1 — Implement

- [x] Add `PasswordCharactersValidator` and update `AUTH_PASSWORD_VALIDATORS`.
- [x] Add backend tests for sign-up and for sign-in with an older password.
- [x] Add `password.ts`: rule check, strength rating and generator.
- [x] Add the page check and update the Turkish and English message.
- [x] Add Generate, Copy and the meter to the sign-up page.
- [x] Add frontend tests.

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Baselines before changes | `auto:test` | Backend 467 tests OK, frontend 276 tests OK |
| Backend suite | `auto:test` | 470 tests OK, in a one-off container of the project's API image with this source mounted |
| Frontend tests and build | `auto:check` | 285 tests OK; `npm run build` OK |
| No request when the rule is not met | `manual:ui` | Message shown, 0 API requests |
| Generate, Copy and blocked clipboard | `manual:ui` | Field filled and shown, copied text matches, blocked clipboard gives the message. Checked with a stand-in clipboard |
| Meter in both languages | `manual:ui` | Hidden when empty; four levels in Turkish and English |
| No request or browser storage from generating and rating | `manual:ui` | 0 API requests; storage keys unchanged |
| Sign-up card at two sizes | `manual:ui` | Fits at 1440×900 and 375×812 with the message and meter shown, no scrolling |

Limitation: no account was created through the page. The local API still runs an image with the
old rule; the new rule is covered by the backend tests.

- [x] Record every automatic command result.
- [x] Confirm the commit trailer uses `Spec: signup-password-rule`.
