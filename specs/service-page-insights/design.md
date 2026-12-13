---
slug: service-page-insights
title: Service page insights — release markers and comparison, shared cursor, range in the address with drag-select, local dependency map, plain checks and single-copy notes
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-13 12:40
updated: 2026-12-13 13:05
---

# Design — Service page insights

## Approach

The work is built in the order where each step reuses the one before it:

1. **Address and shared cursor (frontend).**
   - `ServiceDetailView` reads `aralik`, `baslangic` and `bitis` the same way
     `OverviewView` does, and writes them with `router.replace`.
   - A custom window picks its bucket from its span: up to 2 h uses `1m`, up to 8 h `5m`,
     and above that `15m`. This keeps the request under `SERIES_MAX_POINTS`.
   - `composables/shared-cursor.ts` holds one `ref<number | null>` per group key. Every
     `HoverChart` in the group writes it on pointer move or key focus and draws the cursor
     from it.
   - Drag-select is a pointer-down / move / up sequence on the plot that draws a shaded
     band. Releasing over at least 2 buckets writes the window. A plain click keeps today's
     behaviour.
2. **Local map (frontend).** `ServiceMapLocal.vue` takes `callers`, `callees` and the overview
   service statuses that the page already has. No new request.
3. **Releases (backend and frontend).**
   - `GET /api/telemetry/v1/releases/` reads `DeploymentEvent` for one service and
     environment, at most 10 from the last 7 days.
   - For each release it folds `TelemetryAggregate` minute rows for the three HTTP metrics
     over `[t−30m, t)` and `[t, t+30m)`, using the same folding as the series view
     (event-weighted average, max p95).
   - The verdict rules are in the API contract below.
   - Release marks on the charts come from the same response, filtered to the chart window.
     The incident chart asks for the incident's services and their direct dependencies.
4. **Checks and single-copy note (backend and frontend).**
   - `GET /api/telemetry/v1/checks/` reads `TelemetryFeature` rows of the service in the
     window. For each signal it returns the window's typical value (median) and the usual
     value: the median over the 24 hours before the window, without flagged windows.
   - `flagged` is true when a `DetectionDecision` with `is_anomaly` in the window has a
     reason naming that feature field, for example `static.latency_p95_ms.warning` or
     `isolation_forest.univariate_guard.memory_average_mb`.
   - A decision whose reasons name no field (only `isolation_forest.outlier`) sets
     `unattributed_minutes`. The section then says "Bu dakikalarda servis genel olarak
     farklıydı, tek bir ölçüme bağlanamadı." so it never reads "all normal" while an
     incident or deviation exists.
   - `instance_count` is the highest number of distinct instances serving in the same minute
     (`http.server.request_count`, `runtime.cpu.usage`) over the last 24 hours. A distinct
     count over the whole day counted restarts and worker containers (3–6 per demo service),
     so it would never show the note. Only the number is returned.

## Blocking decisions

### Data ownership and retention

- Status: `not_applicable: no new data is stored; both endpoints read DeploymentEvent, TelemetryAggregate, TelemetryFeature and DetectionDecision rows that already exist`
- Scope, source and retention/deletion behaviour: unchanged. A comparison window that runs
  past the aggregate retention returns `not_enough_data`. The single-copy dismissal is a
  browser-local preference (`localStorage`), never sent to the server.
- Migration required: no

### Authentication and query visibility

- Status: `confirmed` (approved 2026-12-13 with the spec)
- Access mode and scope: `IsDashboardUser` on a `WorkspaceScopedView`, as for
  `TelemetrySeriesView`. `environment` and `service` are required. Every query filters on
  the resolved workspace through the scoped manager. The releases window is fixed at the
  last 7 days. The checks window is capped at 24 hours, the series limit.
- Denial behaviour: unknown service → `404 telemetry_service_not_found`. Invalid query →
  `400` with a code. A user outside the workspace gets the existing `403`/`404` behaviour.

### Mutation, audit and logging

- Status: `not_applicable: both endpoints are read-only GETs; no state changes, so no audit entry`
- Audit and safe logging decision: the endpoints log nothing beyond the standard request
  line. Release `description` and `commit` are customer text and are returned to the
  dashboard as today in the incident timeline. They are never logged and never sent to the
  LLM.

### Telemetry contract and privacy

- Status: `confirmed` (approved 2026-12-13 with the spec)
- Schema/version and cardinality controls: the two responses are new versioned read
  contracts (`releases.v1`, `checks.v1`). There is no change to any ingest schema. Instance
  identities never leave the database: only `instance_count`. Responses are bounded to 10
  releases and 7 signals.
- Redaction and external-egress decision: no external egress and no LLM.

### Operational safety

- Status: `not_applicable: read-only endpoints and presentation; no task, retry or fault-injection path changes`
- Retry/idempotency, fault-injection controls and rollback: GETs are idempotent. A revert
  removes the sections, and the page falls back to today's layout. The comparison runs at
  most 20 small aggregate queries per request (10 releases × 2 windows). This is bounded,
  but measured on the demo data before merge.

## Probe findings

- `backend/sentinel/models/telemetry.py` — `DeploymentEvent` (`deployed_at`, `service`,
  `environment`, `deployment_id`, `commit`, `description`) has an index on
  (workspace, environment, service, deployed_at). `TelemetryAggregate` has `instance`.
  `TelemetryFeature` has `cpu_average`, `memory_average_mb`, `db_query_p95_ms`,
  `queue_depth_max`, `failed_task_count`, `latency_p95_ms` and `error_rate`.
- `backend/sentinel/urls.py` — `deployments/v1/` is ingest only, so there is no read
  endpoint for releases yet.
- `backend/sentinel/views/telemetry.py:139` — `TelemetrySeriesView` documents "Never returns
  instances". The checks endpoint keeps that promise by returning a count only.
- `backend/sentinel/serializers/telemetry.py:48-73` — buckets are `1m/5m/15m`, at most 24 hours
  per request and at most `SERIES_MAX_POINTS` points.
- `backend/sentinel/detection/baseline.py:78`, `isolation_forest.py:302-305` — decision reasons
  name feature fields (`static.<field>.*`, `isolation_forest.univariate_guard.<field>`). The
  multivariate `isolation_forest.outlier` names none, hence `unattributed_minutes`.
- `frontend/src/views/ServiceDetailView.vue` — the range comes from `scope.serviceRange`, not
  the address. There are three `HoverChart` panels and a chip chain (`callers`, `callees`
  from `overview.data.dependencies`).
- `specs/archive/2026-12-09-deployment-events/` — releases already appear in the incident
  timeline and context. This spec only reads them.

## Rejected alternatives

| Option | Why not |
|---|---|
| Compute release comparisons in the browser from series calls | 10 releases × 3 metrics × 2 windows = 60 requests; one bounded endpoint is cheaper and testable |
| New thresholds for checks | A second judge disagrees with incidents (spec `incident-signal-consistency`); checks repeat detection's verdict instead |
| Return instance names for the single-copy note | Breaks the "never returns instances" promise; a count is enough |
| A chart library for cursor sync and brushing | Charts are custom SVG; a ~40-line composable suffices |

## API and data contract

- `GET /api/telemetry/v1/releases/?environment=&service=`, contract `releases.v1`:
  - Response: `{ "schema_version": "releases.v1", "results": [ ... ] }`, at most 10
    results, newest first.
  - Each result:
    - `id` (uuid), `deployed_at`, `deployment_id`, `commit` (≤ 12 chars), `description`
    - `before` and `after`: `{ "p95_ms", "error_rate", "requests_per_min", "minutes" }`,
      with `null` for a measure that has no data
    - `verdict`: `steady | worse | better | not_enough_data | too_recent`
    - `changed`: a list of `latency | errors | traffic`
    - `minutes_until_ready`: an integer, or `null`
  - Verdict rules:
    - `too_recent` when the release is less than 30 minutes old.
    - `not_enough_data` when either side has fewer than 20 minutes of data.
    - Otherwise compare after with before:
      - **Response time:** p95 after/before ≥ 1.5 means worse, ≤ 0.67 means better.
      - **Failed rate:** ratio ≥ 1.5 with a rise of at least 1 percentage point means
        worse; the mirror means better.
      - **Requests:** a ratio ≤ 0.5 means worse.
      - Any worse measure makes the verdict `worse`. Otherwise any better measure makes it
        `better`, and anything else is `steady`.
    - The ratios are module constants, documented in the docstring (open question 1).
- `GET /api/telemetry/v1/checks/?environment=&service=&start=&end=`, contract `checks.v1`:
  - Response: `{ "schema_version": "checks.v1", "instance_count": int | null,
    "unattributed_minutes": int, "results": [ ... ] }`
  - `instance_count` is `null` when no aggregate exists in the last 24 hours.
  - Each result: `{ "signal": "latency|errors|cpu|memory|queue|database|tasks", "value",
    "usual", "unit", "flagged", "flagged_minutes" }`. `flagged_minutes` (added during the
    manual check) says how long detection saw the signal differ, and `flagged_value` is the
    median of those minutes, because the window's median can match the usual value.
  - Only signals with at least one non-null feature value in the window are listed.
- Compatibility: both are new routes. Nothing existing changes shape.

## Impact analysis

- **Changed:** service page layout (two new sections and the map), `HoverChart` (marks,
  cursor, brush), `IncidentMetricPanel` (marks), and the two endpoints.
- **Possibly affected:**
  - `HoverChart` is used on the incident page. The marks and cursor are opt-in props, so
    the incident page keeps today's behaviour except for the marks.
  - Saved links with `?karar=` keep working.
- **Risk:**
  - A comparison query cost on large projects; bounded by 10 releases and the existing
    index.
  - Demo data: every demo service restarts and posts a release, so restarts show as
    releases. This is true and stays as is.
- **Recommendation:** build the frontend-only pieces first (address, cursor, map) so they
  can ship even if the backend part needs another round.

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-13 | One spec for package 2 (items 1, 5, 6, 26, 28, 18, 27), all on the service page | Same screen and components, so each component is touched once |
| 2026-12-13 | Approved: checks repeat detection's verdict instead of new thresholds; decisions that name no field show as "genel olarak farklı" | Keeps one story across screens; approved 2026-12-13 |
| 2026-12-13 | Approved: release verdict ratios 1.5× / 0.67× / 0.5×, at least 20 minutes of data on each side | Simple and explainable; approved 2026-12-13 |
| 2026-12-13 | Approved: single-copy note from a distinct-instance count only, hidden per browser | No new stored state; instance names stay private |
| 2026-12-13 | During implementation: `instance_count` is the per-minute concurrent peak on serving metrics, not a 24-hour distinct count | Restarts and worker containers made every demo service look like 3–6 copies |
| 2026-12-13 | During the manual check: checks add `flagged_minutes`; count rows that are zero and usually zero are hidden; a past window labels charts by its end, not "now" | A median alone could read lower than usual while marked different; empty rows were noise; "Şu an" was wrong for a past window |

## Rules consulted

- `CLAUDE.md`, `specs/README.md`, `specs/_template/`
- `frontend/.ai/` rule files, as for `dashboard-at-a-glance` (`frontend/.ai/app.md` does not exist)
- Spec `deployment-events` (archived), spec `incident-signal-consistency`, spec `memory-pressure-detection`
