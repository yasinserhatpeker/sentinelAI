---
slug: two-step-verification
title: Two-step verification with an authenticator app
author: Yasin Serhat Peker
area: backend
status: draft
created: 2026-12-19 13:00
updated: 2026-12-19 14:10
---

# Tasks: Two-step verification with an authenticator app

**Input**: Design documents from `specs/two-step-verification/`

**Prerequisites**: [plan.md](./plan.md), [spec.md](./spec.md), [research.md](./research.md), [data-model.md](./data-model.md), [contracts/api.md](./contracts/api.md), [quickstart.md](./quickstart.md)

**Tests**: Included. Every acceptance criterion except AC-009 is `auto:test`. Tests are written before the code they cover and must fail first.

**Organization**: Tasks are grouped by user story (spec.md: US1 and US2 are P1, US3 and US4 are P2).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: Can run in parallel (different files, no dependencies)
- **[Story]**: The user story the task belongs to (US1–US4)

Backend tests run with `docker compose exec api python manage.py test sentinel.tests.auth.test_two_step`. Frontend checks run with `cd frontend && npx vitest run && npx vue-tsc --noEmit`.

## Phase 0: Probe and gates

- [ ] T001 Read `CLAUDE.md`, `.specify/memory/constitution.md` and the `backend/.ai/` and `frontend/.ai/` files listed in plan.md → Rules consulted.
- [ ] T002 Confirm the five blocking decisions in `specs/two-step-verification/plan.md` are still accurate against the code on `core-development`.
- [ ] T003 Record baselines in the Verification record below: backend test count (`manage.py test`), frontend tests and `vue-tsc`, and `python3 specs/check.py`.

## Phase 1: Setup (Shared Infrastructure)

- [ ] T004 Create branch `feature/two-step-verification` from the latest `core-development`.
- [ ] T005 [P] Add `segno` (pinned minor range) to `backend/requirements.txt` (research.md R7).
- [ ] T006 [P] Add `TWO_STEP_KEY = os.environ.get("SENTINEL_TWO_STEP_KEY", "")` with a comment in `backend/config/settings.py`, an empty `SENTINEL_TWO_STEP_KEY=` in `.env.example`, and pass it to `api` and `worker` in `docker-compose.yml` (research.md R3).

## Phase 2: Foundational (Blocking Prerequisites)

**⚠️ CRITICAL**: No user story work can begin until this phase is complete.

- [ ] T007 Add `TwoStepDevice` (data-model.md `TwoStepDevice.user`, `.secret_encrypted`, `.confirmed_at`, `.last_used_step`, `.created_at`) and `RecoveryCode` (data-model.md `RecoveryCode.device`, `.code_hash`, `.used_at`) to `backend/sentinel/models/identity.py`, and export them from `backend/sentinel/models/__init__.py`.
- [ ] T008 Add `Workspace.require_two_step` (data-model.md `Workspace.require_two_step`) in `backend/sentinel/models/workspaces.py`.
- [ ] T009 Generate and apply the migration inside the local api container (`docker compose exec api python manage.py makemigrations sentinel`, then `migrate`), so the files land in the `local_migrations` volume. Check that `git status` shows no migration file, and record "migration required: two tables and one field" in the Verification record.
- [ ] T010 [P] Write failing unit tests in `backend/sentinel/tests/auth/test_two_step.py` for the core module:
  - RFC 6238 appendix vectors (SHA1, truncated to 6 digits);
  - ±1 step accepted, ±2 refused;
  - a used step refused;
  - key encrypt/decrypt round trip and rotation with two keys;
  - recovery code normalisation (case, dash) and hash;
  - the challenge expires after 5 minutes and after 5 failures.
- [ ] T011 Implement `backend/sentinel/auth/two_step.py`:
  - `totp(secret, step)` and `verify(device, code)` with `select_for_update` on `last_used_step`;
  - `encrypt` and `decrypt` with MultiFernet from `TWO_STEP_KEY`, raising `TwoStepUnavailable` when unset;
  - `new_recovery_codes()` returning 10 plain codes and their hashes;
  - `create_challenge(user, request, method, target)`, `consume_challenge(challenge, request)` with the hashed client address and attempt count;
  - `qr_svg(url)` with segno.

  Make T010 pass.
- [ ] T012 Add `amr` and `auth_time` to tokens: a helper in `backend/sentinel/views/auth.py` that issues the refresh token with both claims, used by `start_session` and `LoginView`, and `RefreshView` copying both onto the next token (research.md R6). Add tests in `backend/sentinel/tests/auth/test_auth.py`: claims present after password sign-in and kept after refresh; old tokens without `amr` still refresh.
- [ ] T013 [P] Write regression tests for AC-008 in `backend/sentinel/tests/auth/test_two_step.py`: an account without a device signs in with a password, Google and GitHub (mocked provider) and company sign-in with exactly today's answers and cookie.

**Checkpoint**: core module, models and claims ready; existing sign-in unchanged.

---

## Phase 3: User Story 1 - Turn on two-step verification (Priority: P1) 🎯 MVP

**Goal**: A person turns it on from Profil with a QR code and gets 10 recovery codes.

**Independent Test**: Turn it on, then check the status endpoint says on with 10 codes left and the secret is never returned again.

### Tests for User Story 1

- [ ] T014 [P] [US1] Contract tests in `backend/sentinel/tests/auth/test_two_step.py` for `GET /api/auth/v1/two-step/`, `POST …/setup/` and `POST …/confirm/` (contracts/api.md):
  - setup returns `otpauth_url`, `qr_svg` and `secret_groups`;
  - setup again replaces a pending device;
  - `409` when already on, `503` without a key, `400 two_step_not_for_sso` for a company-only account;
  - a wrong code keeps it off;
  - confirm returns 10 codes once, and status never returns the secret;
  - only hashes are stored (AC-001, AC-002).

### Implementation for User Story 1

- [ ] T015 [US1] Implement the status, setup and confirm views in `backend/sentinel/views/two_step.py` and route them in `backend/sentinel/urls.py`. Confirm sets `confirmed_at` (data-model.md `TwoStepDevice.confirmed_at`), creates `RecoveryCode` rows, re-issues the session with `otp` in `amr`, and audits `account.two_step_enabled` with no secret.
- [ ] T016 [P] [US1] Add the "Hesap güvenliği" card to `frontend/src/views/ProfileView.vue`:
  - on/off status;
  - setup with the QR code (render the SVG as an image from a `data:` URL, not as inline HTML), the key in groups and a code field;
  - recovery codes with copy and a `.txt` download;
  - TR and EN text in plain language. Use the theme tokens only (no fixed colours), so it works in light and dark.
- [ ] T017 [P] [US1] Frontend tests in `frontend/tests/views/two-step.test.ts`: the card shows setup, sends the code and shows the 10 codes once, and renders in both languages and with the `dark` class.

**Checkpoint**: US1 works on its own (AC-001, AC-002).

---

## Phase 4: User Story 2 - Sign in with a code (Priority: P1)

**Goal**: With it on, password, Google and GitHub sign-in need a code or a recovery code before the session.

**Independent Test**: Password, then code; password, then recovery code; the same recovery code again is refused.

### Tests for User Story 2

- [ ] T018 [P] [US2] Tests in `backend/sentinel/tests/auth/test_two_step.py` (AC-003, AC-004):
  - login with a confirmed device answers `two_step_required` with a challenge and no cookie;
  - verify with a code or an unused recovery code gives the session with `otp` in `amr`;
  - a used recovery code fails, and `recovery_codes_left` counts down;
  - 5 wrong codes or 5 minutes end the challenge (`two_step_expired`);
  - a challenge from another client address fails;
  - `next` and invitation targets survive the step.
- [ ] T019 [P] [US2] Test that the Google and GitHub callbacks redirect to `/login#two-step=<challenge>` for an account with a confirmed device, and start a session as before without one, in `backend/sentinel/tests/auth/test_two_step.py`.

### Implementation for User Story 2

- [ ] T020 [US2] In `backend/sentinel/views/auth.py`, make `LoginView` return a challenge instead of a session when the user has a confirmed device (keeping the lockout and audit).
- [ ] T021 [US2] In `backend/sentinel/views/social.py`, redirect to `/login#two-step=<challenge>` instead of `start_session` when the user has a confirmed device, carrying the target in the challenge.
- [ ] T022 [US2] Implement `POST /api/auth/v1/two-step/verify/` in `backend/sentinel/views/two_step.py`:
  - it consumes the challenge and checks a code (data-model.md `TwoStepDevice.last_used_step`) or a recovery code (data-model.md `RecoveryCode.used_at`);
  - it issues the session with `amr` `[method, "otp"]`;
  - it audits `account.two_step_failed` and `account.recovery_code_used` with `method` and `remaining` only.
- [ ] T023 [US2] Add the code step to `frontend/src/views/LoginView.vue`:
  - it handles a `two_step_required` answer and a `#two-step=` fragment, and clears the fragment after reading it;
  - a 6-digit field and a "Kurtarma kodu kullan" link;
  - an expired challenge returns to the first step with a plain message.
  - TR and EN text; theme tokens only, for light and dark.
- [ ] T024 [P] [US2] Frontend tests in `frontend/tests/views/two-step.test.ts`:
  - the code step appears after `two_step_required` and after the fragment;
  - a recovery code is accepted;
  - an expired challenge resets the form.

**Checkpoint**: US1 and US2 together are the MVP (AC-003, AC-004, AC-008).

---

## Phase 5: User Story 3 - Turn it off or get new recovery codes (Priority: P2)

**Goal**: A current code plus the password (or a sign-in from the last 5 minutes for passwordless accounts) turns it off or renews the codes.

**Independent Test**: Renew, and the old codes fail; turn off, and the password alone signs in again.

### Tests for User Story 3

- [ ] T025 [P] [US3] Tests in `backend/sentinel/tests/auth/test_two_step.py` for `disable` and `recovery-codes` (AC-005):
  - a password account needs the password and a code;
  - a passwordless account needs a code and `auth_time` within 5 minutes, otherwise `403 reauthentication_required`;
  - a wrong code or password changes nothing;
  - old codes stop working after renewal;
  - the audit entries hold no secret.

### Implementation for User Story 3

- [ ] T026 [US3] Implement disable (deletes the device and codes, audits `account.two_step_disabled`) and recovery-codes (replaces the codes, audits `account.recovery_codes_renewed` with `remaining`) in `backend/sentinel/views/two_step.py` and `backend/sentinel/urls.py`.
- [ ] T027 [US3] Add turn-off and renew to the card in `frontend/src/views/ProfileView.vue`. Ask for the password only when the account has one, and send a passwordless person through their provider sign-in when `reauthentication_required` comes back.
- [ ] T028 [P] [US3] Frontend tests in `frontend/tests/views/two-step.test.ts` for turn-off and renew, including the passwordless re-sign-in path.

**Checkpoint**: AC-005.

---

## Phase 6: User Story 4 - A project requires two-step verification (Priority: P2)

**Goal**: An owner requires it; password, Google and GitHub members without it set it up before the project opens; company sign-in members go straight in.

**Independent Test**: Require it, sign in as a member without it, and the setup screen comes before the project.

### Tests for User Story 4

- [ ] T029 [P] [US4] Tests in `backend/sentinel/tests/workspaces/test_two_step_rule.py` (AC-006):
  - `PUT /api/workspaces/v1/security/` is owner-only and audits `workspace.two_step_required_changed` with `required`;
  - project-scoped requests answer `403 two_step_setup_required` for password, Google and GitHub sessions without `otp`;
  - company sign-in sessions and the superuser pass;
  - account endpoints stay reachable.

### Implementation for User Story 4

- [ ] T030 [US4] Add `two_step_blocks()` next to `sso_blocks()` in `backend/sentinel/workspaces/resolution.py`, call it in `resolve_workspace`, and add the security endpoint in `backend/sentinel/views/workspaces.py` and `backend/sentinel/urls.py` (data-model.md `Workspace.require_two_step`).
- [ ] T031 [P] [US4] Add the owner's switch "Bu projede iki adımlı doğrulama zorunlu olsun" to `frontend/src/views/SettingsView.vue`, in TR and EN, with theme tokens only for light and dark.
- [ ] T032 [US4] Add `frontend/src/views/TwoStepSetupView.vue` at `/iki-adimli-dogrulama` in `frontend/src/router/index.ts`. Route there when the API answers `two_step_setup_required`. Reuse the setup part of the Profil card, then refresh the session and return to the project. TR and EN; theme tokens only, for light and dark.
- [ ] T033 [P] [US4] Frontend tests in `frontend/tests/views/two-step.test.ts`: `two_step_setup_required` routes to the setup screen, and finishing setup returns to the project.

**Checkpoint**: AC-006.

---

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T034 Add `backend/sentinel/management/commands/reset_two_step.py` (`<username> --reason`, audits `account.two_step_reset` with the reason's length only) with tests in `backend/sentinel/tests/auth/test_two_step.py` (AC-010).
- [ ] T035 [P] Add a test that runs every two-step path and asserts no captured log line, audit summary or error body contains the key, a code, a recovery code or `otpauth` (AC-007), in `backend/sentinel/tests/auth/test_two_step.py`.
- [ ] T036 [P] Update `docs/security/data-inventory.md` with the new tables, cache entry and key, and add `docs/guides/two-step.md`: set the key first, recovery codes, the reset command, and the project rule.
- [ ] T037 [P] Update `specs/current/accounts-and-sign-in.md`: ways to sign in, the second step, project rule, and remove "no two-step verification" from Known limits.
- [ ] T038 Run the quickstart scenarios 1–9 with a real authenticator app in both languages and both themes (AC-009, `manual:ui`, FR-012), on the latest API (8000) and dashboard (5180). Time scenario 1 from opening Profil to saving the codes (SC-001, under 2 minutes) and the code step in scenario 2 (SC-003, under 20 seconds), and record both times.
- [ ] T039 Tick item 8 in `specs/enterprise-readiness/tasks.md` once this spec closes.

---

## Dependencies & Execution Order

### Phase Dependencies

- Phase 0 → Phase 1 → Phase 2, which blocks all stories.
- US1 (Phase 3) before US2 (Phase 4): a person needs a confirmed device before sign-in can ask for a code.
- US3 and US4 depend on US1, and can run in parallel with each other after US2.
- Phase 7 comes after the stories it covers (T034 after US1; T035 after US4).

### Within Each User Story

- Tests are written first and must fail.
- Then models, the module, views, then the frontend.
- The story is complete before its checkpoint.

### Parallel Opportunities

- T005 and T006; T010 and T013 (different test classes in one file, so write them in sequence if one person does both).
- Within stories: backend tests, frontend card and frontend tests marked [P].
- After US2: US3 and US4 in parallel; T036 and T037 any time after their stories.

## Parallel Example: User Story 1

```bash
Task: "T014 contract tests for status, setup and confirm in backend/sentinel/tests/auth/test_two_step.py"
Task: "T016 Hesap güvenliği card in frontend/src/views/ProfileView.vue"
Task: "T017 card tests in frontend/tests/views/two-step.test.ts"
```

## Implementation Strategy

### MVP First (US1 + US2)

1. Phases 0–2.
2. US1, then US2. Stop and validate: turning it on and signing in with a code both work, and AC-008 still passes.

### Incremental Delivery

US3 (turn off, renew), then US4 (project rule), then Phase 7. One small commit per task group with `Spec: two-step-verification`.

## Notes

- `[P]` tasks touch different files and have no unfinished dependency.
- Migration files never enter the codebase or GitHub (T009 generates them in the container volume only).
- Nothing is committed before the requester approves the commit.

## Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Baselines | `auto:test` | pending (T003) |
| Migration required | `manual:cli` | pending: two tables and one field (T009) |
| AC-001 Setup and stored key | `auto:test` | pending |
| AC-002 Recovery codes | `auto:test` | pending |
| AC-003 Code step before the session | `auto:test` | pending |
| AC-004 RFC vectors, window, replay, limits | `auto:test` | pending |
| AC-005 Turn off and renew | `auto:test` | pending |
| AC-006 Project rule | `auto:test` | pending |
| AC-007 Nothing secret in logs, audit or errors | `auto:test` | pending |
| AC-008 Other sign-in unchanged | `auto:test` | pending |
| AC-009 Real authenticator app, both languages and themes | `manual:ui` | pending |
| SC-001 Turn on in under 2 minutes | `manual:ui` | pending (T038) |
| SC-003 Code step in under 20 seconds | `manual:ui` | pending (T038) |
| AC-010 Superuser reset | `auto:test` | pending |

- [ ] Record every automatic command result.
- [ ] Confirm the commit trailer uses `Spec: two-step-verification`.
