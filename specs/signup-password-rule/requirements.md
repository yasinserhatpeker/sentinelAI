---
slug: signup-password-rule
title: Sign-up password — new rule, password generator and strength meter
author: Yasin Serhat Peker
area: platform
status: active
verification: full
created: 2026-12-17 20:20
updated: 2026-12-17 22:45
branches: core-development
---

# Sign-up password — new rule, password generator and strength meter

## Problem

The sign-up page asks for at least 12 characters. The requester wants a shorter rule: at
least 8 characters, with one capital letter and one special character. The limit is set in
two places today, `AUTH_PASSWORD_VALIDATORS` on the server and `minlength="12"` on the
page, and the refusal message repeats it.

Every sign-up request counts towards the limit of 5 per hour per address, including those
refused for a weak password. A visitor who does not guess the new rule could be locked out
for an hour, so the page must check the rule before it sends anything.

The requester also wants help choosing a password: a button that generates a strong one,
and a meter that shows how strong the typed password is.

## Scope

**In:** the server password rule; the same check on the sign-up page before the request;
the Turkish and English refusal message; a generate button with copy; a strength meter
under the password field; backend and frontend tests.

**Out:** existing passwords, password reset or change, email verification, the sign-up
throttle, Google and GitHub sign-up, a check against leaked-password services, and a hint
that lists the rule under the password field (removed at the requester's wish on
2026-12-13). The meter shows only a bar and one word.

**Existing behaviour preserved:** the sign-up endpoint, its payload and the
`signup_password_weak` error code; refusal of common passwords and of passwords close to
the person's name or email; sign-in with any existing password.

## Acceptance criteria

- [x] Sign-up accepts an 8-character password with a capital letter and a special character → `auto:test`
- [x] Sign-up refuses, with `signup_password_weak`, a password that has 7 characters, no capital letter or no special character → `auto:test`
- [x] Turkish capitals (`Ç Ğ İ Ö Ş Ü`) count as capital letters; letters, digits and spaces do not count as special characters → `auto:test`
- [x] Common passwords and passwords close to the name or email are still refused → `auto:test`
- [x] An account whose stored password does not meet the rule can still sign in → `auto:test`
- [x] The sign-up page shows the refusal message without sending a request when the rule is not met → `manual:ui`
- [x] 1,000 generated passwords each have 16 characters with a small letter, a capital letter, a digit and a special character, contain no look-alike characters, and rate Strong → `auto:test`
- [x] The generator uses the browser's secure random source and never `Math.random` → `auto:test`
- [x] The server accepts a password in the generated format → `auto:test`
- [x] Generate fills the field, shows the password and offers Copy; Copy puts that password on the clipboard, and a blocked clipboard gives a message → `manual:ui`
- [x] The meter rates a password Weak, Fair, Good or Strong; a password that does not meet the rule is always Weak → `auto:test`
- [x] `Password1!`, `Aaaaaaa1!`, `Abcd1234!` and a password built from the person's name or email rate Weak → `auto:test`
- [x] The meter is hidden while the field is empty, follows typing, and states its level in words in Turkish and English → `manual:ui`
- [x] Generating, rating and copying send no request and store nothing in the browser → `manual:ui`
- [x] The message states the new rule in Turkish and English, and no text mentions 12 characters → `auto:test`
- [x] `python manage.py test sentinel --settings=config.test_settings` passes → `auto:test`
- [x] `npm test` and `npm run build` pass in `frontend/` → `auto:check`
- [x] The message, meter and buttons fit the sign-up card at 1440×900 and 375×812 → `manual:ui`

## Affected areas

| Area | Planned change |
|---|---|
| `backend/sentinel/auth/passwords.py` | New validator for the capital letter and special character |
| `backend/config/settings.py` | Minimum length 12 → 8; add the new validator; remove the numbers-only validator |
| `backend/sentinel/tests/workspaces/test_workspaces.py` | Sign-up password cases |
| `backend/sentinel/tests/auth/test_auth.py` | Sign-in with an older password |
| `frontend/src/workspace/password.ts` | New: rule check, strength rating and generator |
| `frontend/src/workspace/plan.ts` | New message |
| `frontend/src/components/public/SignupPage.vue` | `minlength` removed; check before the request; Generate, Copy and the meter |
| `frontend/tests/` | Rule, rating, generator and message tests |

## Open questions

None. The requester decided on 2026-12-17 that one rule applies to every account, including
`createsuperuser` and the operator guide. The minimum length for administrators goes from 12 to 8.
