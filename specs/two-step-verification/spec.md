---
slug: two-step-verification
title: Two-step verification with an authenticator app
author: Yasin Serhat Peker
area: backend
status: draft
created: 2026-12-19 10:30
updated: 2026-12-19 14:10
branches: feature/two-step-verification → core-development
verification: full
---

# Feature Specification: Two-step verification with an authenticator app

**Input**: User description: "Add two-step verification (2FA)." Item 8 of
`enterprise-readiness`, where the roadmap decision is a code from an authenticator app for
password sign-in, with company sign-in relying on the company's own provider. This spec
replaces the unapproved 2026-12-11 draft of the same name, which predates Google and GitHub
sign-in.

## Clarifications

### Session 2026-12-19

- Q: Should a Google or GitHub sign-in also ask for the code when two-step verification is on, or when the project requires it? → A: Yes. SentinelAI cannot see a person's second factor at Google or GitHub; only company sign-in is exempt.
- Q: Is "a project requires it" part of this spec? → A: Yes, with the forced setup screen.
- Q: Who turns it off for a person who lost both phone and recovery codes? → A: The superuser, with an audited server command documented in a guide; no dashboard button.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Turn on two-step verification (Priority: P1)

A person who signs in with a password opens their account security settings, scans a
QR code with an authenticator app (Google Authenticator, Microsoft Authenticator,
1Password and similar), types the 6-digit code it shows, and receives 10 one-time
recovery codes, shown once, to copy or download.

**Why this priority**: Nothing else works until a person can turn it on. On its own it
already protects a stolen password from opening the account.

**Independent Test**: Turn it on for an account, sign out, and confirm that the password
alone no longer opens it.

**Acceptance Scenarios**:

1. **Given** a signed-in person without two-step verification, **When** they scan the code and enter a correct 6-digit code, **Then** it is turned on and 10 recovery codes are shown once.
2. **Given** the setup screen, **When** they enter a wrong code, **Then** it stays off and they can try again.
3. **Given** two-step verification is on, **When** they reopen the settings, **Then** the authenticator key and the recovery codes are not shown again.

---

### User Story 2 - Sign in with a code (Priority: P1)

After a correct password, or after Google or GitHub sign-in, a person with two-step
verification is asked for the current 6-digit code, or one of their recovery codes, before they get into the dashboard.

**Why this priority**: This is the protection itself. Story 1 without it gives nothing.

**Independent Test**: Sign in with the password, then with a code; then with a recovery
code; then try the same recovery code again.

**Acceptance Scenarios**:

1. **Given** an account with two-step verification, **When** the password is correct or Google or GitHub sign-in succeeds, **Then** the person is asked for a code and is not signed in yet.
2. **Given** the code step, **When** a correct current code is entered, **Then** the person is signed in.
3. **Given** the code step, **When** an unused recovery code is entered, **Then** the person is signed in, that code stops working, and they see how many remain.
4. **Given** the code step, **When** 5 wrong codes are entered or 5 minutes pass, **Then** the step ends and the person starts again from the password.
5. **Given** a code that was just used, **When** someone enters it again, **Then** it is refused.

---

### User Story 3 - Turn it off or get new recovery codes (Priority: P2)

A person can turn two-step verification off, or replace their recovery codes, by
entering their password and a current code.

**Why this priority**: Needed for a lost or replaced phone and used recovery codes, but
the feature is usable without it for a first release.

**Independent Test**: Renew the codes and check that the old ones stop working; turn it
off and check that the password alone signs in again.

**Acceptance Scenarios**:

1. **Given** two-step verification is on, **When** the person enters their password and a current code and turns it off, **Then** it is off and the old recovery codes stop working.
2. **Given** two-step verification is on, **When** the person renews the recovery codes with their password and a current code, **Then** 10 new codes are shown once and the old ones stop working.
3. **Given** a wrong password or code, **When** they try either action, **Then** nothing changes.

---

### User Story 4 - A project requires two-step verification (Priority: P2)

A project owner turns on "require two-step verification". Members who sign in with a
password and have not set it up are sent to set it up before the project opens.

**Why this priority**: Enterprise buyers ask for it, but individual protection (stories
1–3) comes first.

**Independent Test**: Require it in a project, sign in as a member without it, and
confirm the setup screen comes before the project.

**Acceptance Scenarios**:

1. **Given** a project that requires it, **When** a member without it signs in with a password, **Then** they are sent to set it up and the project opens only after that.
2. **Given** a project that requires it, **When** a member signs in through the project's company sign-in, **Then** they are not asked, because the company's provider handles it.
3. **Given** a project that requires it, **When** a member without it signs in with Google or GitHub, **Then** they are sent to set it up before the project opens.

---

### Edge Cases

- A person loses their phone and their recovery codes: the superuser turns it off with an audited server command; the person then sets it up again.
- The phone's clock is slightly off: a code from one step (30 seconds) before or after is accepted.
- Two sign-ins race with the same code: only one succeeds.
- The installation has no encryption key for authenticator keys: nobody can turn it on, and the guide says to set the key before anyone does.
- An account that signs in only with Google or GitHub has no password: it turns two-step verification on like anyone else, and turning it off or renewing codes asks for a current code and a fresh Google or GitHub sign-in instead of the password. Company-only accounts are not offered it.
- A correct password leads to the code step, which shows the password was right. The existing lockout (5 failed passwords per address and identifier for 15 minutes) limits guessing, and the code step has its own limit.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: A person who signs in with a password, Google or GitHub MUST be able to turn on two-step verification by scanning a QR code or typing the authenticator key, then confirming one correct code.
- **FR-002**: Turning it on MUST give exactly 10 recovery codes, shown once, each usable once.
- **FR-003**: When it is on, a correct password or a Google or GitHub sign-in MUST lead to a code step and MUST NOT sign the person in until a correct current code or an unused recovery code is given.
- **FR-004**: The code step MUST end after 5 wrong codes or 5 minutes, MUST refuse a code that was already used, and MUST accept a code from one 30-second step either side of the current one.
- **FR-005**: Turning it off and renewing recovery codes MUST require a current code and the password, or a fresh Google or GitHub sign-in for an account without a password.
- **FR-006**: A project owner MUST be able to require two-step verification for the project's members who sign in with a password, Google or GitHub; such members MUST be sent to set it up before the project opens, and MUST still be able to reach the setup.
- **FR-007**: Company sign-in sessions MUST NOT be asked for a code; the company's provider handles the second factor.
- **FR-008**: The authenticator key MUST NOT be shown again after setup, and recovery codes MUST NOT be stored in a readable form.
- **FR-009**: Turning it on, turning it off, a failed code, use of a recovery code, renewing codes and changing the project rule MUST be written to the audit trail, without any authenticator key, code or recovery code.
- **FR-010**: No log, error message or telemetry MUST contain an authenticator key, a code, a recovery code or the setup link.
- **FR-011**: Accounts without two-step verification, and Google, GitHub and company sign-in, MUST keep working as today unless a requirement above says otherwise.
- **FR-012**: The settings, sign-in and setup screens MUST work in Turkish and English and in both themes, in plain language.
- **FR-013**: The superuser MUST be able to turn off a person's two-step verification with a server command that is written to the audit trail; there is no dashboard control for it.

### Key Entities *(include if feature involves data)*

- **Second factor of a person**: belongs to one account; holds the encrypted authenticator key, when it was confirmed and the last accepted time step. Deleted when turned off or with the account.
- **Recovery code**: belongs to one second factor; kept only as a one-way hash with the time it was used.
- **Project rule**: whether the project requires two-step verification, set by the owner.

## Acceptance criteria *(mandatory)*

- [ ] AC-001 Setup gives a QR code, a typed key and a setup link; only a correct code turns it on; the authenticator key is stored encrypted and never returned again → `auto:test`
- [ ] AC-002 Exactly 10 recovery codes, shown once, stored only as hashes, each accepted once → `auto:test`
- [ ] AC-003 A password, Google or GitHub sign-in with two-step verification on gives a code step and no session; only a correct code or an unused recovery code gives the session → `auto:test`
- [ ] AC-004 Codes match the RFC 6238 test vectors; one step either side is accepted; a used step is refused; 5 wrong codes or 5 minutes end the step → `auto:test`
- [ ] AC-005 Turning off and renewing need a current code and the password, or, for an account without a password, a sign-in from the last 5 minutes → `auto:test`
- [ ] AC-006 A project that requires it sends password, Google and GitHub members without it to setup before the project, and company sign-in members straight in → `auto:test`
- [ ] AC-007 No log, audit entry or error contains an authenticator key, code, recovery code or setup link → `auto:test`
- [ ] AC-008 Accounts without it, Google, GitHub and company sign-in behave as before → `auto:test`
- [ ] AC-009 Setup, sign-in, recovery and turning off work with a real authenticator app, in both languages and themes → `manual:ui`
- [ ] AC-010 The superuser's server command turns off a person's two-step verification and writes an audit entry → `auto:test`

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A person can turn on two-step verification in under 2 minutes, from opening settings to saving the recovery codes.
- **SC-002**: With two-step verification on, a correct password alone opens 0 accounts in the test suite.
- **SC-003**: Signing in with a code adds one step and under 20 seconds for a person with their phone at hand.
- **SC-004**: 0 authenticator keys, codes or recovery codes appear in logs, audit entries or telemetry during the test suite and the manual run.

## Assumptions

- Only a code from an authenticator app (time-based, 6 digits, 30 seconds) is offered. SMS and email codes, passkeys and "remember this device" are out of scope.
- The authenticator key is encrypted with an installation encryption key kept in the environment, like the existing company sign-in and notification keys.
- The superuser is not forced by a project rule, as with the existing company sign-in rule.
- Recovery codes are the person's own way back when the phone is lost.
- Turning on two-step verification does not end the person's other sessions.

## Open questions

None. The three questions were answered on 2026-12-19 (see Clarifications).
