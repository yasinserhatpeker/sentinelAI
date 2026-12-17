---
slug: dashboard-landing-language
title: A dashboard that speaks the same visual language as the landing page
author: Yasin Serhat Peker
area: frontend
status: done
created: 2026-12-12 15:40
updated: 2026-12-18 00:07
---

# Tasks — A dashboard that speaks the same visual language as the landing page

- [x] T1 Shared styles: unboxed `dash-panel`, section rule and heading, dot-and-word status.
- [x] T2 Shell: lighter project switcher and active navigation item.
- [x] T3 Overview: state sentence, experiment line, ruled figures, grey and orange chart (AC1, AC2, AC3).
- [x] T4 Incident detail: Deviation, Incident, First step sections, no nested card, plain checks list (AC4, AC5).
- [x] T5 Lists: ruled incident and notification rows, select mode, honest notification tags (AC4, AC6).
- [x] T6 Service detail: state sentence and grey and orange chart (AC1, AC2).
- [x] T7 Copy in Turkish and English for every new sentence (AC7).
- [x] T8 Type check, unit tests, manual check in both themes and languages, recapture landing screenshots (AC8).

## Archive gate

All acceptance criteria pass, the manual check covers each changed page in light and dark
themes and in both languages, and the landing screenshots show the new dashboard.

## Decisions (approved 12 Dec 2026)

1. The sidebar stays and becomes lighter.
2. Orange replaces the warning amber for deviation severity. Red stays only for critical.
3. This spec runs before `interactive-overview`.

## Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| AC1–AC7 | `manual:ui` | T1–T8 above, completed 2026-12-12: each changed page checked in both themes and languages |
| AC1, AC4, AC7, AC8 | `auto:check` | 2026-12-18: checked again against the current code. Every test named in this record exists and passes. Backend 496 tests OK, frontend 289 tests OK, `vue-tsc --noEmit` exit 0. |
