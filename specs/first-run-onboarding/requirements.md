---
slug: first-run-onboarding
title: First-run onboarding — setup first for an empty project, a guided connection and a page-by-page tour in Turkish and English
author: Yasin Serhat Peker
area: frontend
status: active
verification: full
created: 2026-12-13 15:30
updated: 2026-12-13 18:20
branches: feature/first-run-onboarding
---

# First-run onboarding

This is inserted between package 2 (`service-page-insights`) and package 3 of the dashboard
UI/UX plan, at the user's request on 2026-12-13. Package 3 starts after this spec is archived.

## Problem

Someone who opens SentinelAI for the first time does not understand most of what they see:

- **An empty project lands on an empty overview.** After sign-up, or after creating a project,
  the router sends everyone to `/genel-durum`. With no services connected, the person sees an
  empty-state page. The setup page that would fix this is the seventh item in the menu.
- **The setup page is written for people who already know it.** All three steps, the plan
  box, the key list and the advanced options are open at once. Nothing says which connection
  method fits which situation. Nothing says what to do once the first measurement arrives.
- **The tour points at menu items, not at the screen.** `SentinelTour` cuts a hole around a
  sidebar link and shows one sentence per page. It never shows what the status line, the
  service lines, the deviation map, the normal band, the checks, the releases or the incident
  steps mean. It starts on the first visit in this browser, before there is anything to show.
- **The "seen" flag is per browser.** The same person gets the tour again on another browser,
  but never again on this one, even after connecting their first service.

## Scope

**In:**

1. **Setup first for an empty project.** When the current project is not the demo project
   and has no services sending data, the dashboard home, the login landing and a project
   switch go to `/kurulum` instead of `/genel-durum`. While the project has no data, the
   menu shows Kurulum first with a small "1/3"-style progress mark. Once data arrives, both
   go back to normal.
2. **Guided setup for the first connection.** The guide was shaped by a competitor review on
   2026-12-13; see "Competitor patterns" below. While the project has no data, the setup page
   works as a three-step guide:
   - A progress bar shows the three steps: Anahtar, Bağlantı, Kontrol.
   - Only the current step is open. A finished step folds into one line with a check mark and
     an "Değiştir" link.
   - **The page opens with the demo.** Before step 1, a card offers "Önce örnek veriyle
     gezin". It switches to the demo project, where the tour runs on real-looking data, so
     nothing has to be connected first. The card shows only to people who can open the demo
     project. Self-service accounts are not demo members today.
   - **The connection step asks about the person's situation, not the method.** It asks
     "Servisleriniz nasıl çalışıyor?" and offers three large choices, each with one line
     saying who it is for:
     - "Docker Compose kullanıyorum"
     - "Uygulamam zaten OpenTelemetry kullanıyor"
     - "Bir OpenTelemetry Collector'ım var"
     Only the chosen path's instructions show. The others stay one click away.
   - **A test send before the real service.** Right after the key, one copyable `curl` line
     sends a test request with that key to the Sentinel address. When it arrives, the page
     says "Anahtar ve adres doğru" within seconds. The test stores no telemetry, creates no
     service and never counts as a connected service. It only shows that the key and the
     network path work.
   - The check step starts by itself after the person copies the settings.
   - **What to check when nothing arrives.** If no data arrives within 3 minutes, a short
     ordered list replaces the plain wait message. It can be expanded at any time:
     - The service was restarted after the settings were added.
     - The key is the one just created and not revoked. A failed test send points here.
     - The Sentinel address is reachable from the server. The test send line checks this.
     - The environment name matches.
     The existing 10-minute timeout stays, now with the same list.
   - On success, a panel names the connected services and offers two actions: "Paneli
     tanıyın", which starts the tour, and "Genel duruma git".
   - The plan box, the key list and the advanced options sit under one closed "Diğer
     ayarlar" section until the first data arrives. After that, the page looks as it does
     today.
3. **Page-by-page tour.** The tour highlights real parts of each page, not menu items. Each
   step shows a card with a title, one or two plain sentences, its position ("3 / 12") and
   Geri, İleri and Turu bitir. The tour moves between pages by itself. The steps, in order:
   - Genel durum: the status line, the figures row, the per-service lines, the deviation map.
   - Servisler: the charts with the normal band, the checks, the releases, the dependencies.
   - Olaylar: the incident list, then the three incident steps (Sapma, Olay, İlk adım),
     where "İlk adım" is explained as a suggestion that the person decides on.
   - Bildirimler: where incident notifications land.
   - Deneyler: the demo-only fault experiments.
   - A last card says where to replay the tour.
   A step whose part is missing on screen (for example no incident yet) shows its card in the
   middle of the screen instead of being skipped silently.
4. **When the tour starts.** It starts once by itself in these cases:
   - after the first successful connection, when the person picks "Paneli tanıyın" or
     opens the overview for the first time after it;
   - on the first visit to the demo project.
   It never starts on an empty project. It can be replayed at any time from the account menu
   and from the Başlarken page.
5. **"Seen" belongs to the person, not the browser** (open question 1). Finishing or closing
   the tour records it on the person's profile, so another browser does not show it again.
6. **Both languages.** Every tour and setup string exists in Turkish and English with the same
   steps in the same order. The text follows the plain-language rules. There is no first
   person, no method or engine names and no jargon. Explanatory text lives only inside the
   tour card and on the Başlarken page. Pages get no new permanent hint lines (user feedback,
   2026-12-13).
7. **Başlarken stays the reference page.** It keeps the flow, the screens and the terms. Its
   top gains "Turu başlat" and, while the project has no data, "Kurulumu tamamla".

**Out:**

- Videos, animated walkthroughs or third-party onboarding libraries.
- Per-role tours (owner, member, viewer). One tour fits all; steps a viewer cannot act on
  still explain what they see.
- Email or in-app reminders for an unfinished setup.
- Changes to how measurements are collected or checked.

## Competitor patterns

This is a summary of the review from 2026-12-13, built from public docs and blogs. The
in-app screens were not viewed directly.

- **Pick the situation first.** Sentry asks for the platform, Grafana Cloud uses
  Connections → OpenTelemetry, Dynatrace asks for the machine type, and SigNoz asks for the
  data source. Each shows only the matching instructions.
- **The key is already in the command.** Datadog, Honeycomb and SigNoz put the key and
  address straight into the command. SentinelAI already fills the new key into step 2.
- **Live first-data confirmation.** Sentry waits for the first event, Grafana has "Test
  connection", and Dynatrace shows a panel when the first spans arrive.
- **Ordered troubleshooting.** SigNoz says to wait 2–3 minutes, check the address and key,
  test reachability, then check the firewall. New Relic has similar "no data appears" steps.
- **Explore before connecting.** Splunk has a Playground for the "empty org" problem, and
  Dynatrace and Honeycomb have sandboxes. SentinelAI's demo project plays the same role.
- **Out of scope for now.** Datadog and New Relic offer CLI or AI-assisted installs that find
  the stack.

## Constraints

- Tenant, service and environment scope stay explicit. "Has data" is read through the
  existing workspace-scoped overview or setup check, never across projects.
- The tour never changes data. It does not open, take or close incidents. It does not start
  experiments.
- Keyboard, focus and motion:
  - Esc ends the tour. Arrow keys and Enter move between steps.
  - Focus stays in the card while the tour is open and returns where it was afterwards.
  - Reduced motion turns off the spotlight movement.
- At 820 px and below, the card sits at the bottom of the screen. The highlighted part stays
  visible above it.
- No new tracking or analytics events.

## Acceptance criteria

- [ ] AC1 — In a non-demo project with no services, `/app`, the login landing and a project
      switch open `/kurulum`. In the demo project, and in a project with data, they open
      `/genel-durum` → `auto:test`
- [ ] AC2 — While the project has no data, the menu lists Kurulum first with a progress mark.
      The mark and the reordering disappear once a service sends data → `auto:test` +
      `manual:ui`
- [ ] AC3 — The setup page shows the three-step guide, with one step open at a time and
      "Diğer ayarlar" closed. After first data it shows today's full page → `auto:test` +
      `manual:ui`
- [ ] AC4 — A successful check shows the connected service names with "Paneli tanıyın" and
      "Genel duruma git". "Paneli tanıyın" opens the overview and starts the tour at step 1 →
      `auto:test` + `manual:ui`
- [ ] AC5 — The tour highlights the named page parts in the listed order and moves between
      pages by itself. A missing part shows a centred card. The demo-only step appears only in
      the demo project → `auto:test` + `manual:ui`
- [ ] AC6 — The tour starts by itself only after the first connection or on the first demo
      visit, never on an empty project, and only once per person → `auto:test`
- [ ] AC7 — Finishing or closing the tour stores "seen" on the profile. A second browser
      signed in as the same person does not start it. Replay from the account menu and
      Başlarken always works → `auto:test` + `manual:ui`
- [ ] AC8 — Every new string exists in TR and EN with identical step lists. No string uses
      first person, method or engine names, or jargon. No page outside the tour and Başlarken
      gains a hint line → `auto:test`
- [ ] AC9 — Keyboard and focus work as described. Reduced motion and the 820 px bottom card
      work → `manual:ui`
- [ ] AC10 — `npx vitest run`, `npx vue-tsc --noEmit` and the backend suite pass → `auto:check`
- [ ] AC11 — Every changed screen is checked on the newest UI build at 1440, 1024 and 375 px,
      in light and dark, in TR and EN → `manual:ui`
- [ ] AC12 — The guided setup shows the "Önce örnek veriyle gezin" card first. Picking it
      opens the demo project and starts the tour → `auto:test` + `manual:ui`
- [ ] AC13 — The connection step asks about the person's situation with three choices and
      shows only the chosen path's instructions → `auto:test` + `manual:ui`
- [ ] AC14 — The test send line, run with a valid key, makes the page say "Anahtar ve adres
      doğru". Afterwards the project has no new service, no stored telemetry and
      `service_count` is unchanged. A wrong or revoked key gets 401, and the page points to
      the key item → `auto:test` + `manual:ui`
- [ ] AC15 — With no data after 3 minutes, the ordered check list appears. It is also shown
      at the 10-minute timeout → `auto:test` + `manual:ui`

## Open questions (resolved 2026-12-13 with the proposed answers)

1. **Where "seen" lives.**
   - Proposed: one nullable `tour_seen_at` field on `UserProfile`, read and written through
     the existing `me/v1/profile/` endpoint. This is a model change. Agents never generate
     migrations, so local Docker generates one per environment.
   - Alternative: keep it per browser, which needs no backend change. The tour would then show
     again on another browser.
2. **Who gets the setup-first landing.**
   - Proposed: everyone in an empty non-demo project. Members who cannot create keys see the
     guide read-only, with "Anahtarı proje sahibi oluşturur".
   - Alternative: owners and admins only. Members would land on the overview empty state.
3. **Tour length.** Proposed: 12 steps (Genel durum 4, Servisler 4, Olaylar 2, Bildirimler 1,
   Deneyler 1 in demo only), plus a closing card. A shorter 6-step version would keep one step
   per page.
4. **What the test send records.** Proposed: nothing but the key's existing "last used"
   time. The page watches that time to confirm the test. The alternative is a real OTLP
   metric under a reserved service name. That would leave a fake service in the project, and
   the checks would have to filter it out everywhere.
5. **Branch base.** The newest UI (white theme, new mark, incident steps) is on
   `fix/ux-review-findings` (PR #97), not yet in `core-development`. Proposed: build on that
   branch and open this PR after PR #97 is merged.
