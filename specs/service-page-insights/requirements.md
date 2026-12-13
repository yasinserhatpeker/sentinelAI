---
slug: service-page-insights
title: Service page insights — release markers and comparison, shared cursor, range in the address with drag-select, local dependency map, plain checks and single-copy notes
author: Yasin Serhat Peker
area: platform
status: active
verification: full
created: 2026-12-13 12:40
updated: 2026-12-13 13:05
branches: feature/service-page-insights
---

# Service page insights

Package 2 of the dashboard UI/UX plan (items 1, 5, 6, 26, 28, 18, 27). Research and
competitor notes: `dashboard-market-research-v3.md` in the shared session notes.

## Problem

The service page shows three charts, a chain of dependency chips and recent incidents.
It cannot answer the questions an operator asks first on that page:

- **Did a release cause this?** Deployment events are stored (`DeploymentEvent`, spec
  `deployment-events`), but only the incident timeline shows them. The charts have no
  release marks, and there is no before-and-after view per release (Datadog deployment
  tracking, Coroot Deployments tab).
- **What happened at this minute on the other charts?** Each chart has its own hover. Nothing
  lines the three charts up at the same moment (Grafana shared crosshair, uPlot cursor sync).
- **Can I send this view to someone?** The range lives only in a store
  (`scope.serviceRange`). The address does not carry it, and a narrower window cannot be
  picked on a chart (Grafana `from`/`to`, drag to zoom).
- **Who calls this service and what does it call?** The chip chain shows names in one line
  with no health per neighbour (Coroot local map: callers left, dependencies right).
- **Which part is off: CPU, memory, queue, database?** The page shows only latency, errors and
  traffic, although these signals are already collected as features (Coroot check tabs with
  "status + condition" sentences).
- **Is it fragile?** Nothing says that a service runs as a single copy (Coroot Risks).

## Scope

**In:**

1. **Release marks (item 1).** A thin vertical mark on each service chart and on the incident
   chart for every deployment of that service in the window. Pointing at it says "Yeni sürüm
   · v2.4.1 · 14:02". The incident chart also marks releases of direct dependencies, labelled
   with the service name.
2. **Releases section (item 26).** A "Sürümler" section on the service page, listing the last
   10 releases in the last 7 days, newest first. Each row has the version, how long ago it
   went out, and a before-and-after comparison of the 30 minutes on each side:
   - The comparison covers response time (p95), failed request rate and request rate.
   - One plain sentence sums it up: "Belirgin bir değişiklik yok.", "Yanıt süresi
     yayından sonra 2,1 katına çıktı." or "Karşılaştırma için yeterli veri yok."
   - A release less than 30 minutes old says how many minutes are left before the
     comparison is ready.
3. **Shared cursor (item 6).** Pointing at any service chart shows the same moment on all
   three charts, with each chart's value. Leaving the chart clears the cursor everywhere.
4. **Range in the address and drag-select (item 5).**
   - The service page reads and writes `?aralik=1h|6h|24h`, as Genel durum already does.
   - Dragging across a chart picks a custom window, written as
     `?baslangic=<ISO minute>&bitis=<ISO minute>`.
   - A "Tüm aralığa dön" control clears it.
   - Custom windows stay within the existing 24-hour series limit and the retention.
5. **Local dependency map (item 28).** The chip chain becomes a three-column map: callers on
   the left, this service in the middle, the services it calls on the right. Each neighbour
   shows its current status glyph and links to its own page. Up to 6 neighbours appear per
   side; any more are folded into "+N daha".
6. **Checks (item 18).** A "Kontroller" section with one row per signal the service sends:
   - The signals are response time, failed requests, CPU, memory, queue, database time and
     failed tasks.
   - Each row has a status glyph and one plain sentence, for example "Bellek 412 MB,
     normalde 380 MB." or "Kuyruk en çok 1.240 iş bekledi, normalde 90."
   - A signal the service does not send is not listed.
   - A row is marked "farklı" only when an existing detection decision in the window names
     that signal. There are no new thresholds (see open question 2).
7. **Single-copy note (item 27).** When the service never served from more than one instance
   at the same minute in the last 24 hours, the checks section shows the note "Bu servis tek kopya
   çalışıyor. Bu kopya durursa servis de durur." The API returns only that peak number of
   concurrent instances, never their names. The note can be hidden in this browser.

**Out:**

- New detection thresholds or a new detector (checks show what detection already decided).
- Release marks on the Genel durum chart (kept for a later package to avoid crowding the rows).
- Writing or editing deployments from the dashboard; the ingest contract is unchanged.
- Workspace-wide dismissal of the single-copy note (no new stored state).
- A project-wide dependency map (item 10, a later package).
- LLM use of any kind.

**Existing behaviour preserved:**

- `deployment.v1` ingest, the incident timeline release rows and the root-cause context are
  unchanged.
- The series endpoint keeps its contract: one folded series per service, no instances.
- The "dün ile karşılaştır" (compare with yesterday) toggle and the `?karar=` decision link
  keep working.
- `scope.serviceRange` stays the default when the address has no range.

## Acceptance criteria

- [x] AC1 — A deployment inside the window draws a mark on every service chart. Pointing at
      the mark or focusing it shows version and time. On the incident chart, dependency
      releases are labelled with their service → `auto:test`, `manual:ui`
- [x] AC2 — `GET /api/telemetry/v1/releases/` returns at most 10 releases of one service in
      one environment from the last 7 days, newest first. For each release it returns
      before/after p95, failed rate and request rate over 30 minutes, plus a `verdict` of
      `steady | worse | better | not_enough_data | too_recent` and `minutes_until_ready`.
      Another workspace's releases are never returned → `auto:test`
- [x] AC3 — The release verdict is `worse` only when a measure moves past the fixed,
      documented ratio and the "after" window has at least 20 minutes of data. Otherwise it
      is `steady` or `not_enough_data` → `auto:test`
- [x] AC4 — Pointing at one service chart shows the cursor and value at the same minute on
      all three charts. Keyboard focus on a chart point does the same. Leaving clears all
      → `auto:test`, `manual:ui`
- [x] AC5 — `?aralik=` and `?baslangic=&bitis=` load the matching window on the service page.
      Dragging writes them; "Tüm aralığa dön" removes them. Invalid or over-24-hour values
      fall back to the stored range without an error → `auto:test`, `manual:ui`
- [x] AC6 — The dependency map shows callers, the service and callees in three columns with
      status glyphs and links. More than 6 on one side folds into "+N daha". On a 375 px
      screen the columns stack → `manual:ui`
- [x] AC7 — `GET /api/telemetry/v1/checks/` returns, for one service and window, only the
      signals the service sends, with the window value, the usual value and `flagged`
      (true only when a detection decision in the window names that signal). It also
      returns `instance_count` for the last 24 hours as a number only → `auto:test`
- [x] AC8 — The checks section shows one plain sentence per signal and the single-copy note
      when `instance_count` is 1. Hiding the note keeps it hidden in this browser
      → `auto:test`, `manual:ui`
- [x] AC9 — Every new string exists in TR and EN. No string uses first person, method or
      detector names, semicolons or "Label: value" colons → `auto:test`
- [x] AC10 — `npx vitest run`, `npx vue-tsc --noEmit` and the backend suite pass
      → `auto:check`
- [x] AC11 — Every changed screen is checked at 1440, 1024 and 375 px, light and dark,
      TR and EN, with "Hareketi azalt" on → `manual:ui`

## Affected areas

| Area | Planned change |
|---|---|
| `backend/sentinel/views/telemetry.py`, `serializers/telemetry.py`, `urls.py` | Two read-only endpoints: releases and checks |
| `backend/sentinel/telemetry_pipeline/` | A small comparison helper over `TelemetryAggregate`; no pipeline change |
| `backend/sentinel/tests/` | Endpoint, scope and verdict tests |
| `frontend/src/views/ServiceDetailView.vue` | Range in the address, releases, checks, map |
| `frontend/src/components/dashboard/HoverChart.vue`, `IncidentMetricPanel.vue` | Release marks, shared cursor, drag-select |
| `frontend/src/composables/` | `shared-cursor.ts` |
| `frontend/src/components/dashboard/` | `ServiceMapLocal.vue`, `ServiceChecks.vue`, `ReleaseList.vue` |
| `frontend/src/api/` | Typed clients for the two endpoints |

## Open questions

Resolved 2026-12-13 by Yasin Serhat Peker (approved with the proposed answers):

1. Release verdict: worse at p95 ≥ 1.5×, failed rate ≥ 1.5× and +1 point, or requests ≤ 0.5×; better is the mirror; at least 20 minutes of data on each side.
2. Checks repeat detection's verdict; no new thresholds. Decisions that name no signal show as "genel olarak farklı".
3. The single-copy note shows in the demo project too.
4. One branch and one PR, built in the order address and cursor, map, releases, checks.
