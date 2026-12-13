---
slug: first-run-onboarding
title: First-run onboarding — setup first for an empty project, a guided connection and a page-by-page tour in Turkish and English
author: Yasin Serhat Peker
area: frontend
status: active
created: 2026-12-13 15:30
updated: 2026-12-13 18:20
---

# Design — First-run onboarding

## Approach

1. **"Has data" from what the dashboard already loads.** `CurrentWorkspace.service_count` and
   `is_demo` already come with the workspace. A small helper `needsSetup(workspace)` returns
   true for `!is_demo && service_count === 0`. There is no new endpoint and no polling beyond
   the setup page's existing connection check, which already refreshes the workspace when a
   service connects.
2. **Landing.** `dashboardHome` is `/panel`, the layout route, which no longer redirects by
   itself. The router guard loads the workspace and sends `/panel` to `landingPath()`:
   `/kurulum` when `needsSetup` holds, otherwise `/genel-durum`. The login landing, `/app` and
   the project switch (`workspace.select`) go through `/panel`. Deep links (`/olaylar/:id`,
   `?next=`) are untouched. The logo still links to the overview, as its label says.
3. **Menu.** `DashboardLayout` puts the Kurulum item first while `needsSetup` holds. It shows
   a progress mark: the step reached on the setup page, 1–3. Steps are kept in a small
   `setup-progress` store, in memory and in session storage for this project only.
4. **Guided setup.** `SetupView` gets a `guided` mode (`needsSetup`):
   - A `SetupProgress` bar with the three steps.
   - `SetupStep` wrappers that fold finished steps into one line with "Değiştir".
   - `ConnectionChoice` with the three methods as large radio cards, each with one line on
     when to pick it.
   - A success panel with the two actions.
   - The plan box, the key list and the advanced options move into a closed
     `<details>` "Diğer ayarlar".
   Additions from the competitor review:
   - **Demo card.** A card sits above step 1 for people who can open the demo project
     (`workspace.available` lists it). It sets a session flag and switches to the demo. The
     layout reads the flag once and starts the tour even if it was seen. Self-service accounts
     are not members of the demo, so they do not see the card. Opening the demo to every
     account is an access change and is left to a separate spec.
   - **Situation choice.** `ConnectionChoice` asks "Servisleriniz nasıl çalışıyor?". The three
     answers map to the existing modes: compose, direct and collector. The chosen mode is kept
     in session storage. The other modes stay behind "Başka bir yol seçin".
   - **Test send.** A `TestSend` block sits right after key creation. It shows
     `curl -sS -X POST -H "Authorization: Bearer <key>" <origin>/api/otlp/v1/ping`. The page
     polls the key list every 3 seconds for up to 2 minutes, until that key's `last_used_at`
     is set. Then it shows "Anahtar ve adres doğru".
   - **Check list.** A `NoDataChecklist` appears 3 minutes into the connection check and at
     the 10-minute timeout. It lists four ordered items with plain fixes. Each fix is a
     sentence, not a command dump.
   When `needsSetup` turns false, the page renders as today. Code samples, key creation and
   the connection check are reused, not rewritten.
5. **Tour engine.** The current `SentinelTour` and `stores/tour.ts` are extended rather than
   replaced:
   - **Step shape.** Each step has an id, a route, a CSS target (`[data-tour="..."]`), a title,
     a text and an optional `demoOnly` flag.
   - **Moving between pages.** The store navigates with `router.push` and waits for the
     target to appear. It waits up to 2 seconds with `requestAnimationFrame` and a
     `MutationObserver`. If the target does not appear, it shows the card centred.
   - **Highlight.** The highlight hole follows the element's box. It scrolls the element into
     view, smoothly unless reduced motion is on, and re-measures on resize and scroll.
   - **Narrow screens.** Below 820 px the card is a bottom sheet. The page scrolls so the
     element sits above it.
   - **Service step.** The tour opens the first service that is off its normal, because it
     has the most parts to show. Otherwise it uses the selected service or the first one.
   - **Visible part.** The outline is clipped to the screen for parts taller than it. A
     `scroll-margin-top` keeps the part below the sticky top bar.
   - **Sidebar.** Menu items use `data-tour="nav-…"`, so page parts never collide with them.
   - **Targets.** Page parts get `data-tour` attributes: `ov-status`, `ov-figures`,
     `ov-lines`, `ov-map`, `svc-charts`, `svc-checks`, `svc-releases`, `svc-deps`,
     `inc-list`, `inc-steps`, `notifications`, `experiments`.
6. **Start rules.** `tour.maybeStart(context)` decides when the tour starts by itself:
   - The project must have data, or be the demo project.
   - The person must not have seen it yet (`profile.tour_seen_at` is null).
   - One of these must be true: this is the first overview visit after a connection in this
     session (a flag set by the setup success panel), or this is a first visit to the demo
     project.
   The "Paneli tanıyın" button starts the tour directly. Replay calls `tour.start()` and
   ignores "seen".
7. **"Seen" on the profile (open question 1).**
   - **Model.** `UserProfile` gains `tour_seen_at = DateTimeField(null=True, blank=True)`.
   - **Profile endpoint.** `me/v1/profile/` reads the field and accepts
     `{"tour_seen": true}`. The server sets the time, and the call is idempotent.
   - **Fallback.** Until the profile has loaded, the existing local flag acts as a fallback,
     so a slow profile call cannot start the tour twice.
   - **Migration.** None is generated by agents. Local Docker generates it per environment.
8. **Copy.**
   - All strings live in `onboarding/tour.ts` and `onboarding/setup-guide.ts` through
     `defineCopy({ tr, en })` with identical shapes.
   - The Başlarken copy stays in `home-copy.ts` and gains the two buttons.
   - Tests check that both languages have the same step ids.
   - The existing guards cover the copy: first person, jargon, semicolons and colons.

## Blocking decisions

### Data ownership and retention
`not_applicable` — No telemetry, incident or analysis data is created or kept. `tour_seen_at`
is one timestamp on the person's own profile. It is removed with the profile.

### Authentication and query visibility
`confirmed (approved 2026-12-13 with the spec)` — The profile endpoint already serves only the signed-in person. "Has data" uses
`service_count` from the workspace the person is a member of. Open question 2 decides whether
members without key rights also land on setup.

### Mutation, audit and logging
`confirmed (approved 2026-12-13 with the spec)` — The only write is `tour_seen` on the person's own profile. It is not a project
setting, so it is not added to the project change history. The decision is recorded here for
approval.

### Telemetry contract and privacy
`not_applicable` — No telemetry contract changes. No analytics or tracking events are added.

### Operational safety
`confirmed (approved 2026-12-13 with the spec)` — The tour never mutates incidents or starts experiments. The new
`POST /api/otlp/v1/ping` is an ingestion-key route that stores nothing. It fails closed on bad
keys, ignores the body and is limited to 20 requests a minute per key.

## Probe findings

- `onboarding/tour.ts` has 6 steps targeting sidebar items via `data-tour` on the nav links.
  `TOUR_STORAGE_KEY` is per browser. `SentinelTour.vue` already has the dim and hole, a
  centred card below 820 px, focus return and Esc.
- `router/access.ts` sets `dashboardHome = "/genel-durum"` as a constant.
- `SetupView.vue` already has the three numbered steps, the three connection modes, key
  creation that fills step 2, and a 10-minute connection check that names the connected
  services.
- `CurrentWorkspace` carries `service_count` and `is_demo`.
- `UserProfile` has only `language` and `theme`.

## Rejected alternatives

| Option | Why not |
|---|---|
| A third-party tour library (Shepherd, Driver.js, Intro.js) | The existing tour already has the dim, the hole and focus handling. A library adds weight and its own look. |
| A separate onboarding route with its own wizard pages | It duplicates the setup page. People would learn a screen they never see again. |
| Hint text on each page instead of a tour | The user asked for pages without permanent explanatory lines (2026-12-13). |
| Auto-start the tour on first login regardless of data | It explains empty charts. It starts after first data or in the demo instead. |
| Test send as a real OTLP metric under a reserved service name | It leaves a fake service and stored telemetry in the project, and every screen would have to hide it |
| A CLI or AI-assisted installer like Datadog Pup or New Relic guided install | Much larger scope, and needs local access to the person's machine. Revisit after first-run works. |

## API and data contract

- `POST /api/otlp/v1/ping` is the test send:
  - **Auth.** It uses `WorkspaceIngestionKeyAuthentication`, the same `snt_` bearer key as the
    OTLP routes. Missing, wrong or revoked keys get 401 `authentication_failed`, as the OTLP
    routes do.
  - **Body.** Never read.
  - **Response.** `200 {"status": "ok"}`. Nothing else is returned, not even the project
    name.
  - **Side effects.** None, apart from the key's existing `last_used_at` update. For a key
    used earlier, that update is throttled to once a minute. The view updates it directly
    when it is older than 5 seconds, so a repeated test still confirms.
  - **Logs.** One line with the key prefix; the request log adds the correlation ID. No secret is logged.
  - **Limit.** The ingestion routes have no shared throttle, so the view keeps its own: 20
    requests a minute per key prefix in the cache, then 429 `ingest_ping_throttled`.

- `GET /api/me/v1/profile/` adds `"tour_seen_at": string | null` (ISO-8601, UTC).
- `PATCH /api/me/v1/profile/` accepts `"tour_seen": true`. The server sets `tour_seen_at`
  to now if it is empty and ignores the request otherwise. `false` is rejected with 400. Replay
  does not clear the field.
- Model change, recorded here for local migration generation:
  `UserProfile.tour_seen_at = models.DateTimeField(null=True, blank=True)`.

## Impact analysis

- **Router.** `access.ts` and `index.ts` change, as does the project switch in
  `ProjectMenu.vue`.
- **Layout.** `DashboardLayout.vue` changes for the menu order, the progress mark and the tour
  start call.
- **Setup.** `SetupView.vue` gets the guided mode. New components: `SetupProgress`,
  `ConnectionChoice` and the success panel.
- **Tour.** `SentinelTour.vue`, `stores/tour.ts` and `onboarding/tour.ts` change.
  `data-tour` attributes are added on Overview, Service, Incidents, Notifications and
  Experiments.
- **Profile.** The profile store, the `UserProfile` model, the profile serializer, the view
  and their tests change.
- **Tests.** Router landing, `needsSetup`, start rules, step parity between TR and EN,
  centred fallback, profile endpoint idempotency, and copy guards.

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-13 | Inserted between package 2 and package 3 | User request, 2026-12-13 |
| 2026-12-13 | Extend the existing tour and setup page, no new library or route | Reuses the tested dim, hole and focus code and the tested connection check |
| 2026-12-13 | Explanations only inside the tour card and on Başlarken | User feedback on filler text the same day |
| 2026-12-13 | Approved with the proposed answers: seen on the profile, setup landing for everyone in an empty project, 12 steps plus a closing card, test send records only the key's last use, built on the PR #97 branch | User approval, 2026-12-13 |
| 2026-12-13 | Demo card only for people who can open the demo project | Self-service accounts are not demo members; widening access is out of scope |
| 2026-12-13 | The ping keeps its own per-key limit (20 a minute) | The ingestion routes have no shared throttle to reuse |
| 2026-12-13 | Added from the competitor review at the user's request: demo first, situation choice, test send, no-data check list | The common patterns across Sentry, Grafana Cloud, Dynatrace, SigNoz and Splunk |

## Rules consulted

`specs/README.md`, `CLAUDE.md` invariants, `frontend/.ai/app.md`, the plain-language rule
(no jargon, no first person), and the no-filler rule (no permanent hint lines).
