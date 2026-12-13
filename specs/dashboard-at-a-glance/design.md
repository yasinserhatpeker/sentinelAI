---
slug: dashboard-at-a-glance
title: Dashboard at a glance — one status line, a readable deviation map, incident duration and list columns, a steady incident header, phone actions and message links
author: Yasin Serhat Peker
area: frontend
status: active
created: 2026-12-13 10:03
updated: 2026-12-13 10:20
---

# Design — Dashboard at a glance

## Approach

Everything is built from data the dashboard already has. Logic goes into small pure
helpers with tests; components only render their view models (rule: no business logic in
chart components).

1. **Status line** — `incidents/glance.ts` → `statusLine({ lead, services, faults,
   overviewStatus, seriesError, now })` returns `{ tone, text, to } | null`. Inputs are the
   lead incident (`leadIncident`), `overview.data.services[].status`, `activeFaults` and the
   load states already on `OverviewView.vue`. Rendered as one `<p role="status">` above
   `ov-figures`, with no new card.
2. **Deviation map** — `deviationCells` already gives minutes per cell. Add
   `rowSummary(row, cellMinutes, start)` → `{ total, spans: [{ from, to, minutes }] }`.
   Each row becomes a focusable group (`tabindex="0"`, `aria-label` = service + spans);
   cells stay `aria-hidden`. Levels get a pattern through `background-image`
   (none / sparse dots / dense dots / diagonal / solid) on top of the existing amber ramp,
   and the ramp is checked for 3:1 between neighbours in both themes. A visible total sits
   at the row end, and one sentence under the map summarises the busiest row.
3. **Incident header** — `incidents/duration.ts` → `incidentClock(incident, now)` returns
   `{ kind: "ongoing" | "calm" | "resolved", minutes, lastMinutes }`. "Calm" = open or
   investigating and `now - last_seen_at > 5 min`. `last_seen_at` moves forward with every
   joined deviation (`backend/sentinel/incidents/correlation.py:202`). A shared
   one-minute `now` ref (`composables/minute-clock.ts`, one interval, stopped on unmount)
   drives the header and the rows.
4. **Steady header** — `.incident-head` becomes `position: sticky; top: 0` inside the
   detail scroll container on wide screens only; a short link row (Özet · Kanıt · Kayıt ·
   Etkilenen servisler) uses in-page anchors and moves focus to the section heading.
   With "Hareketi azalt", scrolling is instant.
5. **Phone bar** — at `max-width: 640px` the existing action buttons render a second
   time inside a `position: sticky; bottom: 0` bar at the end of the panel, with
   `padding-bottom: env(safe-area-inset-bottom)`; the top copies are hidden at that
   width. Same handlers and permissions, so there is no second state path.
6. **List rows** — `IncidentRow` gets `when` from `relativeWhen(started_at, now)` and a
   duration from `incidentClock`.
7. **Notification focus** — backend `incident_link()` appends `?kaynak=bildirim`; the
   in-app inbox uses the same builder or the same suffix. In `IncidentsView`, when
   `route.query.kaynak === "bildirim"` and the selected incident is not resolved and the
   user can change status, focus goes to the primary action after the detail renders,
   one line "Bu olaya bildirimden geldiniz." shows, and `router.replace` removes the
   parameter.

## Blocking decisions

### Data ownership and retention

- Status: `not_applicable: no new data is stored; every value is derived from fields the API already returns`
- Scope, source and retention/deletion behaviour: unchanged.
- Migration required: no

### Authentication and query visibility

- Status: `not_applicable: no new query or endpoint; the same workspace- and environment-scoped incident and overview endpoints are read`
- Access mode and scope: unchanged; actions still follow `workspace.can("incident.change_status")`.
- Denial behaviour: a viewer arriving from a notification gets no focus move and no action bar.

### Mutation, audit and logging

- Status: `not_applicable: no new state-changing path; the existing take, assign and resolve calls are reused unchanged`
- State-changing paths: none new.
- Audit and safe logging decision: unchanged.

### Telemetry contract and privacy

- Status: `confirmed`
- Schema/version and cardinality controls: no telemetry change.
- Redaction and external-egress decision: the only change to outgoing Slack/Teams content
  is the fixed query `?kaynak=bildirim` on a link that already carries the incident id.
  No new data leaves the system; the parameter carries no personal or telemetry data.

### Operational safety

- Status: `not_applicable: frontend presentation and a link suffix; no task, retry or fault-injection path changes`
- Retry/idempotency, fault-injection controls and rollback: a revert of the commit restores the old behaviour; old links without the parameter keep working.

## Probe findings

- `frontend/src/views/OverviewView.vue` — figures, `lead`, `activeFaults`, `overview.status`
  and `seriesError` already exist; the status line needs no new request.
- `frontend/src/components/dashboard/DeviationMap.vue` — cells are `<i>` with a `title`
  only; levels 1–4 are an amber ramp on `--tint-grey-bg`; no text alternative.
- `frontend/src/telemetry/overview-chart.ts:62` — `cellLevel(minutes, cellMinutes)` gives 0–4.
- `frontend/src/components/dashboard/IncidentWorkspace.vue:179` — `timeline` already
  computes start clock and minutes; `last_seen_at` is not used in the header.
- `frontend/src/components/dashboard/IncidentWorkspace.vue:118` — the side panel starts at
  1180 px; the phone bar threshold is separate.
- `frontend/src/components/dashboard/IncidentRow.vue` — row meta shows status pill, a
  clock string and the owner.
- `backend/sentinel/incidents/correlation.py:202` — `last_seen_at` advances with each
  joined deviation.
- `backend/sentinel/notifications/messages.py:61` — `incident_link()` returns
  `{PUBLIC_URL}/olaylar/{id}` for Slack and Teams.

## Rejected alternatives

| Option | Why not |
|---|---|
| A new summary card above the figures | Adds a block; spec `dashboard-ui-refresh` removed heavy panels |
| Make every map cell focusable | Up to 96 tab stops per row; one focusable row with spans is enough |
| A separate mobile action component with its own handlers | Two state paths for one action |
| Slack/Teams interactive "Take" button | Out of scope in spec `incident-notifications` (incoming webhooks only) |
| Showing seconds-level live timers | Noisy, and the data is minute-based |

## API and data contract

- Endpoint(s): none new.
- Event/schema fields: none.
- Query parameters and response shape: new optional page query `kaynak=bildirim` on
  `/olaylar/:id`, read once and removed; unknown values are ignored.
- Compatibility: links without the parameter behave as today.

## Impact analysis

- Changed: Genel durum head, deviation map, incident header and rows, phone layout of
  the incident panel, notification link suffix.
- Possibly affected: spec `incident-signal-consistency` (recovering status and the one
  title — read, not changed); spec `dashboard-ui-refresh` (layout tokens, AC13 empty
  states — not touched); spec `presentation-ux-improvements` accessibility audit (this
  spec helps it); spec `incident-notifications` (message content — link only).
- Risk: sticky head inside the narrow-screen `<dialog>`; mitigated by applying sticky only
  on wide screens and the bar only at ≤ 640 px.
- Recommendation: one PR, three commits — (1) helpers + tests, (2) overview and map,
  (3) incident header, rows, phone bar and notification link.

## Package plan (context for later specs)

| Package | Items | Spec |
|---|---|---|
| 1 — At a glance | 15, 16, 3, 13, 24, 25, 20 | this spec |
| 2 — Charts and releases | 1, 5, 6, 26, 28, 18, 27 | later |
| 3 — Incident depth and noise | 2, 14, 9, 17, 7, 19, 8 | later (8 with `observability-gaps-plan`) |
| 4 — Discovery and growth | 4, 10, 11, 12, 21, 22, 23 | later (23 needs a product decision) |

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-13 | 28 research items split into four packages of seven, by screen and dependency | User request |
| 2026-12-13 | Package 1 is frontend-only apart from a link suffix | Fast, low-risk first delivery |
| 2026-12-13 | assumption: status line adds "slow service, no incident yet" between the recovering and experiment states | Otherwise a degraded service without an incident would read "Her şey normal"; needs requester confirmation |
| 2026-12-13 | assumption: calm text reads "Sakinledi · son sapma 12 dk önce · toplam 42 dk" and does not promise automatic closing | Automatic resolution needs three quiet windows and may not apply to every case; needs requester confirmation |
| 2026-12-13 | assumption: AC2's "3:1 between adjacent levels" cannot hold for five steps on one ramp (3⁴ = 81:1 exceeds the 21:1 maximum); levels keep their shades and gain patterns plus a text total and an accessible name instead | Pattern and text satisfy "colour is not the only means"; AC2 wording to be changed with requester approval |
| 2026-12-13 | Manual check: stripes drawn with the card colour, not the amber ink, and the sticky head moved out of `<header>` | The amber stripes vanished on the dark theme, and a sticky child of the header could only stick inside the header |
| 2026-12-13 | AC11: rows per service are the default and the combined chart stays a switch; colours unchanged | The palette already passes the colour-blind checks; the tangle came from five lines sharing one narrow band. Rows give each line its own space (small multiples). Each row has its own scale, so comparing heights across rows is left to the service table |

## Rules consulted

- `CLAUDE.md`
- `specs/README.md`
- `frontend/.ai/README.md`, `frontend/.ai/frontend-ai-rules.md`, `frontend/.ai/project-conventions.md`, `frontend/.ai/template-list-view.md`
- `backend/.ai/README.md`
- Memory: plain UI language (no method/engine/detector labels)
