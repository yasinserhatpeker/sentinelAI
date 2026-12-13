---
slug: first-run-onboarding
title: First-run onboarding — setup first for an empty project, a guided connection and a page-by-page tour in Turkish and English
author: Yasin Serhat Peker
area: frontend
status: done
created: 2026-12-13 15:30
updated: 2026-12-13 12:35
---

# Tasks — First-run onboarding

## Phase 0 — Probe and gates

- [x] Read the existing tour, setup page, router landing, workspace and profile model.
- [x] Resolve open questions 1–5 and confirm the pending blocking decisions (approved 2026-12-13 with the proposed answers).
- [x] Record verification baselines on the branch base before the first change (2026-12-13, fix/ux-review-findings @ 8298af9): `npx vitest run` 58 files / 269 tests passed; `npx vue-tsc --noEmit` exit 0; backend 462 tests OK.

## Phase 1 — Implement

- [x] `needsSetup` helper and landing rule in `router/access.ts`, `/app`, login landing and project switch + tests (AC1).
- [x] Menu order and progress mark in `DashboardLayout` + tests (AC2).
- [x] Guided setup mode: progress bar, folded steps, "Diğer ayarlar" (AC3).
- [x] Success panel with "Paneli tanıyın" and "Genel duruma git" (AC4).
- [x] "Önce örnek veriyle gezin" card that switches to the demo project and starts the tour (AC12).
- [x] Situation choice for the connection step, showing only the chosen path (AC13).
- [x] `POST /api/otlp/v1/ping` (key auth, stores nothing, throttled) + tests; test send block that polls the key's `last_used_at` (AC14).
- [x] No-data check list at 3 minutes and at the 10-minute timeout (AC15).
- [x] Tour steps on page parts with `data-tour` targets, page navigation, wait-and-fallback, bottom sheet below 820 px (AC5, AC9).
- [x] Start rules and replay from the account menu and Başlarken (AC6, AC7).
- [x] `UserProfile.tour_seen_at`, profile serializer and view, idempotent `tour_seen` + tests (AC7). No migration file.
- [x] TR/EN copy in `onboarding/tour.ts` and `onboarding/setup-guide.ts`, parity and copy-guard tests (AC8).
- [x] Manual checks (AC9, AC11). Done on the local stack, `first-run-onboarding` frontend on 5181, API rebuilt from this branch (2026-12-13):
  - 1440 px: all 12 tour steps open their page and outline their part. Placements below, above, right, left and corner. "Sürümler" is centred because the demo's releases are older than the 1 h range.
  - 800 and 375 px: bottom sheet, no sideways scroll. The part scrolls under the top bar after the scroll fix. On a phone the incident list does not open an incident, so "Bir olayın üç bölümü" is centred.
  - Empty project ("deneme"): the project switch lands on /kurulum, Kurulum leads the menu with 1/3, the demo card shows and no tour starts. "Demo projeyi aç" switches to the demo and starts the tour at 1 / 12.
  - Demo first visit: the tour starts by itself. Finishing it wrote `tour_seen_at` (PATCH 200, checked in the database).
  - Guided setup end to end, with the user's go-ahead, on the local "deneme" project (two test keys "kurulum testi" and "kurulum testi 2", one test service `kurulum-test-api`):
    - The key step folds after a key is created and shows the test line. A wrong key got 401. A valid key turned the page to "Anahtar ve adres doğru." within seconds.
    - Choosing "Uygulamam zaten OpenTelemetry kullanıyor" showed only that path. Copying started the check. One OTLP metric connected the service and the success panel showed "kurulum-test-api bağlandı.".
    - Afterwards Kurulum left the top of the menu. "Paneli tanıyın" opened the tour at 1 / 11, with no experiments step outside the demo.
    - Fixes from this run: watching starts even when the clipboard is blocked, a new key closes a reopened key step, and the connection settings stay open while the check waits.
  - Dark theme and English, with the user's go-ahead (switched back to light and Turkish afterwards): the tour ran all 12 steps and the closing card on the right pages at 1440 px with no sideways scroll, and the setup page read correctly.
  - 1024 px: the tour's 12 steps and closing card stay inside the window with no sideways scroll, and the setup page has no sideways scroll.

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| AC1–AC8, AC12–AC15 | `auto:test` | `npx vitest run` 59 files / 278 tests passed; backend `manage.py test sentinel` 467 tests OK (2026-12-13) |
| AC10 | `auto:check` | `npx vue-tsc --noEmit` exit 0 (2026-12-13) |
| AC2–AC5, AC7, AC9, AC11–AC15 | `manual:ui` | passed on the local stack, light and dark, Turkish and English (2026-12-13), see the manual checks task |

- [x] Record every automatic command result.
- [x] Confirm the commit trailer uses `Spec: first-run-onboarding` (6198665, d257148; merged in PR #101).
