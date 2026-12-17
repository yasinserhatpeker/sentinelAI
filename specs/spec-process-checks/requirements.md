---
slug: spec-process-checks
title: Automatic spec checks, closed specs, a light spec and current-state pages
author: Yasin Serhat Peker
area: ci
status: active
verification: full
created: 2026-12-18 00:02
updated: 2026-12-18 00:09
branches: chore/spec-checks → core-development
---

# Automatic spec checks, closed specs, a light spec and current-state pages

## Problem

The spec workflow depends on discipline alone. Measured on 2026-12-18:

1. **Finished work stays open.** 22 specs were active. Three met the archive gate and were
   archived the same day; 19 remain, most with merged code and unticked criteria.
2. **Nothing enforces the rules.** 18 of 44 archived specs were closed with unticked boxes.
   `dashboard-landing-language` is active without checkable criteria, blocking decisions or a
   verification record. `incident-signal-consistency` was built, and `observability-gaps-plan`
   activated, with blocking decisions still `pending`. 19 of 203 non-merge commits name no spec, 4 of them since 1 December.
3. **No page says how the system works today.** The reader has to combine several archived specs.
4. **Every change costs three files.** A one-day change needs the same files as a new model.

The team plans to move to GitHub Spec Kit afterwards, in its own spec. These fixes stay small
and must remain useful after that move.

## Scope

**In:**

- A check script for the rules in `specs/README.md`, run in CI.
- Closing or correcting the remaining active specs, with real evidence only.
- A one-file light spec for small changes.
- Current-state pages, starting with accounts and sign-in.

**Out:** Installing Spec Kit. Judging whether a spec's content is good. Ticking boxes in
archived specs. Application code.

**Existing behaviour preserved:** Draft, approval, active and done keep their meaning. The
three-file spec and the five blocking decisions stay for all work that needs them today.

## Acceptance criteria

- [x] The check fails, naming file and reason, for: a missing file or field, a slug that differs
      from its folder, files of one spec with different statuses, a wrong date format, no
      checkable criteria, or an INDEX row that is missing, doubled or disagrees on status or
      location → `auto:test`
- [x] It fails for an active spec with an undecided or missing blocking decision → `auto:test`
- [x] It fails for an archived spec that is not `done`, has an unticked box, a waived automatic
      criterion or no verification record → `auto:test`
- [x] The specs archived earlier that break a rule, 18 of them with unticked boxes,
      are listed by name as known exceptions; a new one cannot pass, and a listed one that no
      longer needs the exception fails → `auto:test`
- [x] In a pull request, each non-merge commit names an existing spec, or `none (<reason>)` →
      `auto:test`
- [x] The check passes on this repository, needs no packages and runs in an existing required
      CI job → `auto:check`
- [x] A light spec is accepted as one `spec.md`, and refused when it marks any blocking decision
      as applicable → `auto:test`
- [x] Every remaining active spec is archived with evidence, or its open items are listed for the
      requester as something to test, build or drop → `auto:check`
- [ ] `specs/current/accounts-and-sign-in.md` describes today's sign-up, sign-in, sessions and
      connected accounts, and links the code and specs it comes from → `manual:review`
- [ ] Backend, frontend and runtime checks still pass in CI → `auto:check`

## Affected areas

| Area | Planned change |
|---|---|
| `specs/check.py`, `specs/test_check.py` | New check and its tests |
| `.github/workflows/ci.yml` | One step at the start of `runtime-smoke` |
| `specs/README.md`, `CLAUDE.md`, `specs/_template/` | Light spec, current-state pages, how to run the check |
| `specs/current/` | First current-state page |
| `specs/*/`, `specs/INDEX.md` | Closing and corrections |

## Open questions

None. Resolved 2026-12-18 by the requester, who accepted every recommendation:

1. **Old exceptions.** Keep the 18 archived specs as they are and list them by
   name. Ticking their boxes now would claim tests nobody ran.
2. **When a light spec is allowed.** Only when none of the five blocking
   decisions applies, so no new data, access, state change, telemetry or operational risk.
3. **Commits without a spec.** Allow `Spec: none (<reason>)`, for example for a
   licence file or a typo, so the reason is visible.
4. **Current-state pages.** Write one page now, then add or update a page when a
   spec of that area closes. Describing everything at once would not be checked by anyone.
