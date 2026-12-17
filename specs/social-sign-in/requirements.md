---
slug: social-sign-in
title: Sign in and sign up with Google and GitHub
author: Yasin Serhat Peker
area: platform
status: active
verification: full
created: 2026-12-17 22:58
updated: 2026-12-17 23:11
branches: core-development
---

# Sign in and sign up with Google and GitHub

## Problem

The sign-in and sign-up pages show Google and GitHub buttons that only answer "coming soon".
A person has to create a password even when they already have one of these accounts.

## Scope

**In:** signing in and signing up with Google and GitHub; connecting and disconnecting them on
the Profile page; keeping the invitation and the requested page through the round trip;
Turkish and English messages; a setup guide for the two provider apps.

**Out:** other providers, password reset, email verification for password sign-up, choosing a
project on sign-up, reading anything else from Google or GitHub (repositories, contacts,
pictures), and changes to company sign-in (SSO).

**Existing behaviour preserved:** password sign-in and sign-up; company sign-in and projects
that require it; the limit of 5 new accounts per hour per address.

## Acceptance criteria

- [x] A new person gets an account, a free project they own and a session, from either page and with either provider → `auto:test`
- [x] A returning person is recognised by the provider's permanent account ID, also after their email changes there → `auto:test`
- [x] When the email already belongs to an account, nothing is connected or created, and the sign-in page explains what to do → `auto:test`
- [x] A signed-in person can connect Google and GitHub on the Profile page; an account already connected to someone else is refused → `auto:test`
- [x] Disconnecting is refused when it would leave no way to sign in → `auto:test`
- [x] An email the provider does not mark as verified is refused → `auto:test`
- [x] A wrong, missing, expired or reused state, a wrong browser and a failed token check are refused → `auto:test`
- [x] A disabled account cannot sign in; a project that requires company sign-in stays closed to these sessions → `auto:test`
- [x] New accounts count towards the sign-up limit; signing in to an existing account does not → `auto:test`
- [x] An invitation and the requested page survive the round trip, and only dashboard pages are accepted as a destination → `auto:test`
- [x] Only the account ID, email and last sign-in time are stored; no provider token, code or client secret is stored, returned, logged or put in telemetry → `auto:test`
- [x] A provider without credentials shows no button, and its endpoints refuse → `auto:test`
- [x] `python manage.py test sentinel --settings=config.test_settings` passes → `auto:test`
- [x] `npm test` and `npm run build` pass in `frontend/` → `auto:check`
- [ ] Sign-up and sign-in work with a real Google and a real GitHub account → `manual:ui`
- [ ] Both cards and the Profile page look right on desktop and phone, in Turkish and English → `manual:ui`

## Affected areas

| Area | Planned change |
|---|---|
| `backend/sentinel/auth/social.py` | New: the two providers and the identity they return |
| `backend/sentinel/auth/oidc.py` | Flow helpers accept a provider that is not tied to a project |
| `backend/sentinel/views/social.py`, `urls.py` | New endpoints |
| `backend/sentinel/views/auth.py` | Account creation shared by password and provider sign-up |
| `backend/sentinel/models/identity.py` | New `SocialIdentity` model |
| `backend/sentinel/audit/` | New events |
| `backend/config/settings.py`, `.env.example`, `docker-compose.yml` | Four optional settings |
| `frontend/src/views/LoginView.vue`, `components/public/SignupPage.vue` | Working buttons |
| `frontend/src/views/ProfileView.vue` | "Connected accounts" card |
| `docs/guides/`, `docs/security/data-inventory.md` | Setup guide and stored data |

## Open questions

None. The requester decided on 2026-12-17:

1. A person without an account who presses the button on the sign-in page gets one straight away.
2. When the email already has an account, the person signs in the old way first and connects it
   on the Profile page.
