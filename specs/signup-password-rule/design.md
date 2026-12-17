---
slug: signup-password-rule
title: Sign-up password — new rule, password generator and strength meter
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-17 20:20
updated: 2026-12-17 22:45
---

# Design — Sign-up password — new rule, password generator and strength meter

## Approach

**Server.** `MinimumLengthValidator` goes from 12 to 8. A new
`PasswordCharactersValidator` in `sentinel/auth/passwords.py` requires one character where
`str.isupper()` is true and one that is neither alphanumeric nor whitespace. The common
password and similarity validators stay. `NumericPasswordValidator` is removed because a
password with a capital letter can never be numbers only.

**Page.** A small function in the new `frontend/src/workspace/password.ts` checks length, capital
letter (`\p{Lu}`) and special character (not `\p{L}`, `\p{N}` or whitespace). On submit the
sign-up page shows the existing inline `signup_password_weak` message when the check fails
and sends nothing. The server stays the authority: it alone knows the common password list
and the similarity check.

**Generator.** 16 characters from small letters, capitals, digits and `!@#$%*-_=+?`,
without the look-alikes `0 O o 1 l I`. One character comes from each group, the rest from
all of them, then the order is shuffled. Every pick uses `crypto.getRandomValues` and
discards values that would favour some characters. A "Generate" button ("Parola oluştur" in
Turkish) sits on the label row. It fills the field, shows the password and reveals "Copy"
("Kopyala"), which disappears once the person edits the field. Pressing it again gives a new
password. The page never copies on its own, because that would replace what is on the
person's clipboard. `autocomplete="new-password"` stays, so password managers offer to save it.

**Strength meter.** Four segments and one word under the field: Weak, Fair, Good, Strong
(Zayıf, Orta, İyi, Güçlü). The rating is an estimate in bits: length multiplied by log2 of
the size of the character groups used. Before counting, each repeated run, keyboard or
alphabet sequence, year, common password word and part of the name or email is reduced to
one character. Accents are ignored, so Turkish spellings of common words match too.

| Level | Estimate |
|---|---|
| Weak | under 40 bits, or the rule is not met |
| Fair | 40 to 59 |
| Good | 60 to 79 |
| Strong | 80 or more |

The level never blocks sign-up; only the rule does. The word carries the meaning, so colour
is not the only signal, and screen readers get it through `role="meter"` with
`aria-valuetext`. The meter appears only once something is typed.

The server's common-password list has about 20,000 entries and the page carries only a short
list of words, so the server can refuse a password the page rates above Weak. The refusal
message covers that case.

**Message.**

- Turkish: "Parola en az 8 karakter olmalı, bir büyük harf ve bir özel karakter içermeli. Yaygın ya da adınıza benzeyen bir parola seçmeyin."
- English: "Use at least 8 characters with a capital letter and a special character. Avoid common passwords or ones close to your name."

## Blocking decisions

### Data ownership and retention

- Status: `not_applicable: no stored data changes; password hashes are untouched`
- Migration required: no

### Authentication and query visibility

- Status: `confirmed`
- Access mode and scope: the rule applies wherever Django validates a new password: sign-up, `createsuperuser` and the operator guide.
- Denial behaviour: sign-up answers 400 `signup_password_weak`, as today. Sign-in does not validate the rule.

### Mutation, audit and logging

- Status: `not_applicable: no new state-changing path; typed and generated passwords stay in the page until sign-up, and are never logged or stored in the browser`

### Telemetry contract and privacy

- Status: `not_applicable: no telemetry or external egress; rating and generation run in the page`

### Operational safety

- Status: `not_applicable: settings-only rule; reverting the commit restores the old rule, and passwords set meanwhile keep working`

## Probe findings

- `backend/config/settings.py` — minimum length 12, plus similarity, common and numbers-only validators.
- `backend/sentinel/views/auth.py` — `SignupView` counts every request towards `SIGNUP_LIMIT_PER_HOUR = 5` before it validates the password.
- `backend/sentinel/views/auth.py` — sign-in does not call `validate_password`.
- `frontend/src/components/public/SignupPage.vue` — `minlength="12"` triggers the browser's own message, in the browser's language rather than the page's.
- The application has no password reset, so a person who loses a generated password cannot get back in without an administrator. This is why Generate shows the password and offers Copy.
- `frontend/package.json` — no DOM test library, so button and meter behaviour is checked in the browser; the logic is tested as plain functions.
- `docs/guides/operator-access.md` — calls `validate_password`, so it follows the same setting.

- The similarity check is Django's and unchanged. It can miss a whole email name, such as `Charles.babbage` for `charles.babbage@example.test`.

## Rejected alternatives

| Option | Why not |
|---|---|
| Change only the page | The server would still refuse 8 to 11 characters |
| Rule only for sign-up, 12 characters for administrators | Two rules to maintain; the requester chose one rule for everyone |
| Stop counting weak passwords towards the sign-up limit | Changes abuse protection; the page check already avoids wasted attempts |
| `zxcvbn` library for the rating | Better estimates, but a large download for one field and a new dependency; can replace the rating function later |
| Rate on the server | Would send the password on every key press |
| Require at least Good to sign up | Stricter than the rule the requester chose |
| Generate on the server | The password would travel and exist in one more place |
| HTML `pattern` attribute | Shows the browser's generic message instead of the rule |

## API and data contract

- Endpoint(s): `POST /api/auth/signup/`, unchanged
- Event/schema fields: none
- Query parameters and response shape: unchanged
- Compatibility: passwords of 12 or more characters without a capital letter or special character were accepted before and are refused for new accounts

## Impact analysis

- Changed: password rule for new accounts, refusal message, page check, generator and meter on the sign-up page
- Possibly affected: `createsuperuser` and operator account creation
- Risk: 8 characters is weaker than 12 against offline guessing; the common-password check stays to limit this
- Recommendation: one rule for every account

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-13 | At least 8 characters, one capital letter and one special character; no hint under the field | Requester |
| 2026-12-17 | Add a password generator and a strength meter | Requester |
| 2026-12-17 | The same rule for every account, administrators included; spec approved | Requester |

## Rules consulted

- `CLAUDE.md`
- `specs/README.md`
- `backend/.ai/backend-conventions.md`
- `backend/.ai/testing.md`
- `frontend/.ai/project-conventions.md`
