---
slug: social-sign-in
title: Sign in and sign up with Google and GitHub
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-17 22:58
updated: 2026-12-17 23:11
---

# Design — Sign in and sign up with Google and GitHub

## Approach

**Flow.** Pressing a button sends `POST .../start/`. The server stores a one-time state, PKCE
verifier and nonce for 10 minutes, ties them to the browser with an HttpOnly cookie and returns
the provider's address. The provider sends the browser back to the callback, which checks
everything, starts an ordinary session and redirects to the dashboard. This is the flow company
sign-in already uses; its state, HTTPS, timeout, size and token checks are reused.

**Google** is OpenID Connect: the ID token is verified and `sub` is the permanent ID.
`email_verified` must be true. Scopes: `openid email profile`.

**GitHub** has no ID token in this flow. The server exchanges the code, reads `GET /user` for
the numeric `id` and name and `GET /user/emails` for the address that is both primary and
verified, then revokes the token. A failed revocation does not stop the sign-in. Scope: `user:email`.

**Which account.**

| Situation | Result |
|---|---|
| Permanent ID is known | Sign in to that account |
| ID is new, email is new | Create the account, its free project and the connection |
| ID is new, email already has an account | Refuse with `social_link_required` |
| Started from the Profile page | Connect to the signed-in account |

Accounts created this way have no usable password. Their project is named after the person, as
on the sign-up page today.

**Why not connect by email.** SentinelAI does not verify emails on password sign-up. Someone
could register another person's address with their own password and wait. If Google sign-in then
joined that account by email, both people would be inside it. Google also says it is not
authoritative for addresses outside Gmail and Workspace. Company sign-in follows the same rule.

**Invitation and destination.** The pending invitation lives only in page memory and would be
lost when the browser leaves. It is sent in the start request body, kept in the same 10-minute
server state and returned as `/katil#<token>`, the format of the invitation link. The requested
page comes back as `/login?next=...`, where the existing check accepts only dashboard pages. A
refused or cancelled sign-in returns both to the sign-in page, so the person can try again.

**Codes in logs.** The provider returns a one-time code in the callback address. The development
server log and request telemetry would record that address. The query is removed from both, for
this callback and for the existing company sign-in callback.

**Pages.** Both buttons work on both pages. A provider without credentials has no button, and
with neither the "or" line is hidden too. On the sign-up page the buttons are stacked and say
"Sign up with Google" and "Sign up with GitHub", because Google does not allow its name alone as
button text. The Google logo sits on white. The Profile page gets a "Connected accounts" card.

**Messages.** For an email that already has an account:

- Turkish: "Bu e-posta adresiyle zaten bir hesabınız var. Önce her zamanki yönteminizle giriş yapın, sonra Profil sayfasından bağlayın."
- English: "You already have an account with this email. Sign in the way you usually do, then connect it on your Profile page."

## Blocking decisions

### Data ownership and retention

- Status: `confirmed`
- Scope, source and retention/deletion behaviour: `SocialIdentity` holds user, provider, permanent ID, email at last sign-in, last sign-in time and created time. Deleted on disconnect or with the user.
- Migration required: yes, one new table. Generated per environment, not committed.

### Authentication and query visibility

- Status: `confirmed`
- Access mode and scope: start and callback are public; connect, list and disconnect act only on the signed-in person. A session made this way is an ordinary one-day session and does not count as company sign-in.
- Denial behaviour: redirect to the sign-in page with a fixed error code; 400 for the Profile page actions.

### Mutation, audit and logging

- Status: `confirmed`
- State-changing paths: account and project creation, connect, disconnect, session creation.
- Audit and safe logging decision: `account.signed_up` and `account.signed_in` gain `method`; new `account.social_linked`, `account.social_unlinked` and `account.social_refused`. The refusal holds the provider, the code and a hash of the email.

### Telemetry contract and privacy

- Status: `confirmed`
- Redaction and external-egress decision: requests go only to Google and GitHub and carry the client credentials and the one-time code. No project or telemetry data leaves the system. Callback queries are removed from logs and spans.

### Operational safety

- Status: `confirmed`
- Retry/idempotency, fault-injection controls and rollback: each state works once; unique constraints stop double accounts. Emptying the settings turns a provider off. After a rollback, people without a password cannot sign in until the feature is back.

## Probe findings

- `backend/sentinel/auth/oidc.py` — state, PKCE, safe requests and ID token checks exist, but `begin` and `finish` expect a project's provider. `http_json` accepts objects only; GitHub's email list is an array and needs a bearer token.
- `backend/sentinel/models/identity.py` — `ExternalIdentity` always belongs to a project's provider, so it cannot hold these connections.
- `backend/sentinel/views/auth.py` — sign-up creates the user, project, membership and audit records in one block that can be shared.
- `frontend/src/workspace/invitation.ts` — the invitation is in memory only, on purpose.
- `SENTINEL_PUBLIC_URL` is `http://localhost:5174` locally. The callback uses it, so it must name the address being tested.
- Google's live discovery document lists issuer `https://accounts.google.com` and PKCE `S256`.
- GitHub documentation: PKCE `S256` supported; store the durable `id`, never the login or email; revoke tokens that are no longer needed. `DELETE /applications/{client_id}/token` revokes one token.

## Rejected alternatives

| Option | Why not |
|---|---|
| Connect to an existing account by email | Account takeover risk, see above |
| A library such as django-allauth | Brings its own accounts, pages and tables; the checks needed already exist here |
| Google's own script and button | Loads third-party code on the sign-in page and needs a looser content policy |
| Client credentials entered in the dashboard | They belong to the installation, not to a project; secrets stay in the environment |
| Keep the invitation in browser storage | The invitation design rules it out |

## API and data contract

- `GET /api/auth/v1/social/` → `{"providers": ["google", "github"]}`, configured ones only
- `POST /api/auth/v1/social/<provider>/start/` with optional `next`, `invitation` → `{"redirect": "..."}`
- `GET /api/auth/v1/social/<provider>/callback/` → redirect
- `GET /api/auth/v1/social/connections/` → connected providers with email, and whether each can be disconnected
- `POST` and `DELETE /api/auth/v1/social/connections/<provider>/` → start connecting; disconnect
- Settings: `SENTINEL_GOOGLE_CLIENT_ID`, `SENTINEL_GOOGLE_CLIENT_SECRET`, `SENTINEL_GITHUB_CLIENT_ID`, `SENTINEL_GITHUB_CLIENT_SECRET`
- Compatibility: additive; existing endpoints are unchanged

## Impact analysis

- Changed: both public cards, Profile page, one new table, two audit events extended
- Possibly affected: company sign-in, because the flow helpers are shared; its tests must pass unchanged
- Risk: there is no password reset, so a person whose email was registered by someone else cannot use this until an administrator helps
- Recommendation: build both providers together; the second one is small once the flow exists

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-17 | Add Google and GitHub to sign-in and sign-up | Requester |
| 2026-12-17 | A new person is given an account from the sign-in page too | Requester |
| 2026-12-17 | An email that already has an account is connected only after signing in; all decisions above and the spec approved | Requester |

## Rules consulted

- `CLAUDE.md`
- `specs/README.md`
- `backend/.ai/backend-conventions.md`
- `backend/.ai/testing.md`
- `frontend/.ai/project-conventions.md`
- `specs/oidc-single-sign-on/`
