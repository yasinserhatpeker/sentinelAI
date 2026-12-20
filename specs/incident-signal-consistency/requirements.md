---
slug: incident-signal-consistency
title: One status across screens and incident evidence that matches its finding
author: Yasin Serhat Peker
area: platform
status: active
verification: full
created: 2026-12-12 11:58
updated: 2026-12-20 16:43
branches: core-development
---

# One status across screens and incident evidence that matches its finding

## Problem

A user review on 12 Dec found that screens contradict each other and the incident detail
contradicts itself. For a monitoring product this costs trust first:

- Overview shows "1 running incident (reporting-worker)" next to "0 / 5 services deviating,
  all running normally". The service page says "Normal, calm right now" with a link to the
  same open, critical incident.
- The incident finding is about request count (30 → 130), but the chart shows response time.
- The evidence table lists response time "39 ms, normally 89 ms, dropped" as if an
  improvement were evidence; request count, error rate and failed jobs show "—" as normal,
  although the finding quotes "normally 30". The strongest signal (120 failed jobs) is
  at the bottom and is not mentioned.
- The list title ("belirgin sapma sürüyor") differs from the detail title ("servisinde sapma").
- The incident is "Critical" with a 0 % error rate and no reason is given.
- Suggestions are generic ("check the callers and the load balancer") and one asks to read
  error logs, which Sentinel does not collect.

## Scope

**In:**

- Service status that knows about open incidents: a service whose numbers are back to normal
  but has an open incident reads "Back to normal, incident still open", never "all normal".
- The overview deviating count and its sentence use the same rule.
- Incident chart shows the metric of the finding (the top deviation), with the others selectable.
- Evidence table uses the deviations the backend already stored with the incident
  (`metric_deviations`: value, normal, change, score), sorted by score; rows without a normal
  value are grouped under "No usual value yet" instead of showing "—".
- Changes in the healthy direction (latency down, errors down) are not shown as evidence.
- One incident title, used in the list, the detail, notifications and history.
- One sentence explaining the severity ("Critical: failed jobs went from 0 to 120").
- The top of the incident detail says how long it has been open and whether it is still going:
  "42 dk'dır açık · son sapma 3 dk önce", or "12 dk'dır sakin, kapanmayı bekliyor" for a
  recovering incident. Built from the incident's existing `started_at`, `last_seen_at` and `resolved_at` times; no new
  stored data. Added 2026-12-20 from the 13 Dec market research (Sentry shows first and last
  seen at the top of an issue).
- Suggestions: only steps tied to a stored evidence row or a related service; no step that
  needs data Sentinel does not have (logs, traces). With suggestions turned off, the panel says
  so instead of showing nothing.

**Out:** new detectors, model retraining, collecting logs or traces, new notification channels
(see `observability-gaps-plan`).

**Existing behaviour preserved:** detection, correlation and auto-resolve rules; incident
status flow; decision traceability (event IDs, model/version, configuration).

## Acceptance criteria

- [x] AC1 — Overview and service status return `recovering` for a service with an open or
  investigating incident and no fresh deviation; the overview deviating count includes it;
  contract version bumped → `auto:test`
- [x] AC2 — The incident detail payload exposes the stored deviations sorted by score and a
  `lead_metric`; the chart opens on `lead_metric` → `auto:test`
- [x] AC3 — Evidence rows never show a healthy-direction change as evidence; rows without a
  normal value are listed separately → `auto:test`
- [x] AC4 — The list, detail, notification and history titles come from one field → `auto:test`
- [x] AC5 — Each incident has a severity reason built from its lead deviation → `auto:test`
- [x] AC6 — Suggestion steps reference only stored evidence or related services; prompts and
  post-processing reject steps about logs or traces → `auto:test`
- [ ] AC8 — The incident detail header shows the open duration and the time since the last
  deviation, or the quiet duration for a recovering incident, in TR and EN; a resolved incident
  shows how long it lasted → `auto:test`
- [ ] AC7 — Demo check: with an open incident on a recovered service, overview, service page
  and incident tell the same story in TR and EN, light and dark → `manual:ui`

## Affected areas

| Area | Planned change |
|---|---|
| backend overview | `recovering` status, count rule, `overview.v4` |
| backend incidents | `lead_metric`, `severity_reason`, single `title`, stored deviations in the detail payload |
| backend analysis | suggestion prompt and output filter |
| frontend | overview figures, service sentence, incident chart, evidence table, titles, duration line |
| docs | data inventory if the payload gains fields |

## Open questions

Resolved 2026-12-12. The user asked the agent to choose the most sensible option for each:

1. "Recovering" counts on the overview and reads "1 back to normal, incident still open".
2. The resolve rule stays at three quiet five-minute windows. Only the wording changes.
3. This spec only explains severity. Changing the severity rule needs its own spec because it
   touches detection.
