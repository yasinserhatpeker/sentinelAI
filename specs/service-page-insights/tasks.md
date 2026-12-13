---
slug: service-page-insights
title: Service page insights — release markers and comparison, shared cursor, range in the address with drag-select, local dependency map, plain checks and single-copy notes
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-13 12:40
updated: 2026-12-13 13:05
---

# Tasks — Service page insights

## Phase 0 — Probe and gates

- [x] Read applicable rules and reference implementation.
- [x] Record all blocking decisions in `design.md` (all confirmed or not applicable, 2026-12-13).
- [x] Record verification baselines before the first change (2026-12-13, core-development @ 65ba361): `npx vitest run` 53 files / 245 tests passed; `npx vue-tsc --noEmit` exit 0; backend 437 tests OK.

## Phase 1 — Implement

- [x] Service page reads and writes `aralik`, `baslangic`, `bitis`; bucket from span; fallback for invalid values + tests (AC5).
- [x] `composables/shared-cursor.ts`; `HoverChart` cursor group and keyboard focus + tests (AC4).
- [x] `HoverChart` drag-select band and "Tüm aralığa dön" (AC5).
- [x] `ServiceMapLocal.vue` three-column map with status glyphs and "+N daha" (AC6).
- [x] Backend `releases.v1` endpoint, verdict helper and scope tests (AC2, AC3).
- [x] Release marks on service charts and the incident chart; "Sürümler" section (AC1, AC2).
- [x] Backend `checks.v1` endpoint, `flagged` from decision reasons, `unattributed_minutes`, `instance_count` + tests (AC7).
- [x] `ServiceChecks.vue` sentences and the single-copy note with browser-local hide (AC8).
- [x] TR/EN copy and copy guards (AC9).
- [x] Measure the releases endpoint on demo data (query count and time).
- [x] Manual checks at 1440/1024/375 px, light/dark, TR/EN, reduced motion (AC11).

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| AC1–AC5, AC7–AC9 | `auto:test` | backend `test_service_insights` 15 tests OK; frontend `service-window`, `insights`, `shared-cursor`, `service-page-insights`, copy guards pass |
| AC10 | `auto:check` | `npx vitest run` 57 files / 260 tests passed; `npx vue-tsc --noEmit` exit 0; backend suite 452 tests OK |
| AC1, AC4, AC5, AC6, AC8, AC11 | `manual:ui` | 2026-12-13 against a read-only copy of this branch's API on the local demo data: release marks and readout on payments-api, shared cursor across three charts, drag to a window and back (address round-trips), map, checks with single-copy note, releases list; 1440 dark, 375 light, no horizontal overflow |

Releases endpoint on demo data: 1 query, 3 ms; checks over 24 hours: 5 queries, 7 ms.

- [x] Record every automatic command result.
- [x] Confirm the commit trailer uses `Spec: service-page-insights`.
