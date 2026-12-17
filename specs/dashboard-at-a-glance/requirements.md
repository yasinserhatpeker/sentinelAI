---
slug: dashboard-at-a-glance
title: Dashboard at a glance — one status line, a readable deviation map, incident duration and list columns, a steady incident header, phone actions and message links
author: Yasin Serhat Peker
area: frontend
status: active
verification: full
created: 2026-12-13 10:03
updated: 2026-12-18 00:07
branches: feature/dashboard-at-a-glance
---

# Dashboard at a glance

Package 1 of 4 from the dashboard market research (items 15, 16, 3, 13, 24, 25 and 20).
Packages 2–4 get their own specs later; they are listed in design.md → Package plan.

## Problem

A person who opens the dashboard during an incident has to read several things before
they know whether anything is wrong, how long it has been going on and what to do:

- **Genel durum** opens with four number boxes and no sentence. "Is anything wrong right
  now?" is answered only after reading all four (competitors: incident.io's on-call
  design starts from that question; Coroot shows Critical/Warning counts first).
- **The deviation map** shows its levels by colour alone. The minutes behind each cell
  are only in a mouse `title`, so keyboard and screen-reader users get nothing and the
  rule "colour is not the only means" (WCAG 1.4.1) is not met.
- **The incident header** says when the incident started and for how many minutes, but
  not when the last deviation was seen, so "still happening or calming down?" is not
  answered (Sentry: first/last seen; Coroot: started/resolved/duration).
- **The incident list rows** show status, a clock time and the title, but not how long
  the incident has lasted (Coroot's list shows duration and "12h ago").
- **The incident detail** is one long column; the status actions scroll away and there
  is no quick way to the evidence or the record (Datadog and Coroot split the detail).
- **On a phone** the take and resolve actions sit at the top of a long panel.
- **Slack and Teams messages** link to the incident, but the page opens like any other
  visit; the person who came to take the incident still has to find the button
  (PagerDuty lets people take an incident straight from the notification).

## Scope

**In:**

1. **Status line on Genel durum (item 15).** One plain sentence above the figures, built
   from data the page already loads, in this order of precedence: an open incident
   ("1 olay sürüyor: orders-api, 12 dk"), a service back to normal with its incident still
   open, a running fault experiment, a data problem (overview or series failed), otherwise
   "Her şey normal". The sentence links to the incident or page it names.
2. **Readable deviation map (item 16).** Each row ends with its total in words
   ("12 dk sapma"); each level also differs by a pattern, not only by shade; the row is
   one focusable element whose accessible name lists the deviating time spans; the map
   has a one-sentence text summary. Adjacent levels meet 3:1 contrast in both themes.
3. **Duration and last deviation in the incident header (item 3).** "42 dk'dır sürüyor ·
   son sapma 3 dk önce" while open or investigating; "12 dk'dır sakin, kendiliğinden
   kapanmayı bekliyor" when the last deviation is older than one five-minute window;
   "18 dk sürdü" when resolved. The text refreshes every minute without a request.
4. **Steady incident header (item 13).** On wide screens the incident head (title,
   status pills and actions) stays at the top of the detail while it scrolls, with links
   to Özet, Kanıt, Kayıt and Etkilenen servisler.
5. **Phone action bar (item 24).** At 640 px and below, the take/assign and resolve
   actions move to a bar fixed at the bottom of the incident panel.
6. **List row duration and relative time (item 25).** Each incident row shows
   "12 dk önce" (or the date when older than 24 h) and the duration ("18 dk", or
   "sürüyor" while open).
7. **Message links that lead to the action (item 20).** Slack, Teams and in-app
   notification links carry `?kaynak=bildirim`. On such a visit to an open incident the
   page moves focus to the primary action ("Üstlen" or "Bana ata"), shows one short line
   saying the incident came from a notification, and then removes the parameter from the
   address.

**Out:** sparklines or impact numbers in rows (package 3), timeline and notes (package 3),
release markers and chart interactions (package 2), any new endpoint, model field,
store or route, changes to how incidents open, merge or resolve, and Slack/Teams
interactive buttons.

**Existing behaviour preserved:** every route and query parameter in use (`aralik`,
`olcum`, `gorunum`), polling intervals, permissions (viewers still see no actions), the
narrow-screen side panel, keyboard shortcuts, the one incident title from spec
`incident-signal-consistency`, notification content apart from the link query, and the
plain-language rules (no first person, no method or detector names).

## Acceptance criteria

- [x] AC1 — The status line picks the first matching state in the order above and
      links to what it names; with no data it shows nothing rather than "Her şey normal"
      → `auto:test`
- [ ] AC2 — Deviation map rows expose a text total and an accessible name with the
      deviating spans; levels differ by pattern as well as shade; adjacent levels have
      ≥ 3:1 contrast in light and dark → `auto:test` + `manual:ui`
- [x] AC3 — Incident header text covers open, calm (last deviation older than 5 min),
      investigating and resolved, in TR and EN, and updates each minute without a fetch
      → `auto:test`
- [x] AC4 — On wide screens the incident head stays visible while the detail scrolls,
      and the section links move focus to their sections → `manual:ui`
- [ ] AC5 — At 375 px the take/assign and resolve actions are in a fixed bottom bar
      that does not cover the last content and respects the safe-area inset → `manual:ui`
- [x] AC6 — Incident rows show relative time and duration; older than 24 h shows the
      date → `auto:test`
- [ ] AC7 — Notification links (Slack, Teams, inbox) end with `?kaynak=bildirim`; on such
      a visit to an open incident focus lands on the primary action and the parameter is
      removed from the address; for a resolved incident or a viewer nothing extra happens
      → `auto:test` (backend message test and frontend test) + `manual:ui`
- [x] AC8 — Copy guard passes: no first person, no method/detector names, TR and EN
      present for every new string → `auto:test`
- [x] AC9 — `npx vitest run`, `npx vue-tsc --noEmit` and the backend notification tests
      pass → `auto:check`
- [ ] AC10 — Every changed screen checked at 1440, 1024 and 375 px, light and dark,
      TR and EN, with "Hareketi azalt" on → `manual:ui`

- [x] AC11 — (added 2026-12-13 at the requester's request: "the overview chart is a tangle, the
  colours look the same") The overview chart opens with one row per service, each on its own
  scale, with the service name, a written row summary, deviating minutes as amber bands and the
  latest or pointed value on the right. A switch keeps the single combined chart; its choice is
  kept in the browser. In the combined chart each line has a card-coloured ring so crossings stay
  readable. The series colours stay the validated fixed-order palette.

## Affected areas

| Area | Planned change |
|---|---|
| `frontend/src/views/OverviewView.vue` | Status line above the figures |
| `frontend/src/components/dashboard/DeviationMap.vue`, `telemetry/overview-chart.ts` | Row totals, patterns, accessible names, summary |
| `frontend/src/components/dashboard/IncidentWorkspace.vue` | Header duration/last deviation, sticky head, section links, phone bar, notification focus |
| `frontend/src/components/dashboard/IncidentRow.vue` | Relative time and duration |
| `frontend/src/incidents/` (new pure helpers) | Duration, calm state and status-line view models |
| `backend/sentinel/notifications/messages.py` and the inbox link builder | `?kaynak=bildirim` on incident links |
| `frontend/tests/` and backend notification tests | New and updated tests |

## Open questions

Resolved 2026-12-13 by Yasin Serhat Peker (approved with the proposed answers):

1. Status line order: open incident → recovering service → running experiment → data
   problem → all normal.
2. "Calm" = open or investigating and the last deviation is older than five minutes.
3. Notification marker: `?kaynak=bildirim` added on the backend link.
4. Phone action bar from 640 px down only.
5. Deviation map row totals are visible at the row end.
