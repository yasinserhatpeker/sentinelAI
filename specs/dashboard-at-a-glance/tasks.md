---
slug: dashboard-at-a-glance
title: Dashboard at a glance — one status line, a readable deviation map, incident duration and list columns, a steady incident header, phone actions and message links
author: Yasin Serhat Peker
area: frontend
status: active
created: 2026-12-13 10:03
updated: 2026-12-18 00:07
---

# Tasks — Dashboard at a glance

## Phase 0 — Probe and gates

- [x] Read applicable rules and reference implementation.
- [x] Record all blocking decisions in `design.md`.
- [x] Record verification baselines before the first change (2026-12-13): `npx vitest run` 50 files / 219 tests passed; `npx vue-tsc --noEmit` exit 0; `python manage.py test sentinel --settings=config.test_settings` 436 tests OK.

## Phase 1 — Implement

- [x] `incidents/glance.ts` status-line view model + tests (AC1).
- [x] `incidents/duration.ts` incident clock and relative time + tests (AC3, AC6).
- [x] `composables/minute-clock.ts` shared one-minute clock.
- [x] `telemetry/overview-chart.ts` row summary + tests; DeviationMap patterns, totals, accessible rows (AC2).
- [x] OverviewView status line (AC1).
- [x] IncidentWorkspace header duration/calm text, sticky head and section links (AC3, AC4).
- [x] Phone action bar at ≤ 640 px (AC5).
- [x] IncidentRow relative time and duration (AC6).
- [x] Backend `incident_link()` and inbox link suffix + test; frontend notification focus + test (AC7).
- [x] TR/EN copy and copy-guard test (AC8).
- [x] Overview chart rows layout and combined switch + source guard (AC11).
- [x] Manual checks at 1440/1024/375 px, light/dark, TR (AC4, AC10); phone action bar, EN and reduced motion left for review (see record).

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| AC1, AC3, AC6 | `auto:test` | `tests/incidents/glance.test.ts`, `tests/incidents/duration.test.ts` — pass, 2026-12-13 |
| AC2 | `auto:test` | `tests/telemetry/overview-chart.test.ts` (rowSummary), `tests/views/at-a-glance.test.ts` (accessible row, patterns, summary) — pass, 2026-12-13 |
| AC4, AC5 | `auto:test` (source guard) | `tests/views/at-a-glance.test.ts` — pass, 2026-12-13 |
| AC7 | `auto:test` | backend `sentinel.tests.notifications.test_notifications` link assertions; `tests/views/at-a-glance.test.ts` — pass, 2026-12-13 |
| AC8 | `auto:test` | `tests/views/dashboard-scale.test.ts` (first person, now incl. glance.ts and duration.ts), `tests/views/ux-review-fixes.test.ts` (punctuation) — pass, 2026-12-13 |
| AC9 | `auto:check` | `npx vitest run` 53 files / 242 tests passed; `npx vue-tsc --noEmit` exit 0; backend 436 tests OK — 2026-12-13 |
| AC2, AC4, AC7, AC10 | `manual:ui` | 2026-12-13, local stack, dev server on port 5191, demo workspace. 1440 px: status line above the figures, map totals and summary, sticky head stays at 56 px while the section links scroll and focus "Kanıtlar". 1024 px and 375 px: no horizontal overflow, map rows stack on the phone, row time and duration shown. Dark and light: stripe pattern visible on both after the dark fix. Resolved incident opened with `?kaynak=bildirim`: mark removed from the address, no notice, no focus move. |
| AC11 | `auto:test` + `manual:ui` | `tests/views/at-a-glance.test.ts` — pass; on screen 2026-12-13 at 1440 px dark and light (rows, hover value and time, combined switch) and 375 px (name and value above a full-width line, no overflow) |
| AC9 (rerun) | `auto:check` | after AC11: `npx vitest run` 53 files / 245 tests passed; `npx vue-tsc --noEmit` exit 0 |
| AC5 | `manual:ui` | partial — the demo had no open incident, so the phone action bar was not seen on screen; covered by the source guard only |
| AC10 (EN, reduced motion) | `manual:ui` | not checked on screen: switching language or theme saves to the signed-in account; EN copy shape is enforced by the typecheck |

- [x] Record every automatic command result.
- [x] Confirm the commit trailer uses `Spec: dashboard-at-a-glance`.

2026-12-18: checked again against the current code. Every test named in this record exists and passes. Backend 496 tests OK, frontend 289 tests OK, `vue-tsc --noEmit` exit 0.

**Still open:** AC2 asks for 3:1 contrast between neighbouring levels, which the decision log shows is impossible
for five steps, so the requester has to accept the patterns instead. AC5, AC7 and AC10 need an
open incident, English and reduced motion on screen.
