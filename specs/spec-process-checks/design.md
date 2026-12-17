---
slug: spec-process-checks
title: Automatic spec checks, closed specs, a light spec and current-state pages
author: Yasin Serhat Peker
area: ci
status: active
created: 2026-12-18 00:02
updated: 2026-12-18 00:09
---

# Design — Automatic spec checks, closed specs, a light spec and current-state pages

## Approach

**Check.** `specs/check.py` uses only the Python standard library. Run `python3 specs/check.py`
for the files; `--commits <base>..<head>` also checks commit trailers. It prints every problem,
then exits with 1. Old exceptions are a named list inside the script.

**CI.** The check is the first step of `runtime-smoke`, which already fetches the full history
and works out the base commit. The job is already required, so branch protection stays as it is.
It runs before the Docker build and fails within seconds.

**Light spec.** `specs/<slug>/spec.md` holds the problem, criteria, tasks and verification
record. One line states that none of the five blocking decisions applies. If one turns out to
apply, the work moves to the three-file spec. Approval before code stays the same.

**Current-state pages.** `specs/current/<area>.md` describes behaviour, not history, in at most
about 100 lines. Closing a spec adds a step: update the page of its area, if there is one.

**Closing.** For each remaining spec: run its automatic checks again and record the result. A
criterion for the requester goes into one short test list. Code that was never built stays open
or is dropped by the requester. No box is ticked without evidence.

**After this.** Spec Kit also keeps its feature folders under `specs/`. The rules, exceptions and
commit check stay useful there; file names and required fields would change in one place.

## Blocking decisions

### Data ownership and retention

- Status: `not_applicable: repository files only, no stored data`
- Migration required: no

### Authentication and query visibility

- Status: `not_applicable: no endpoint or query`

### Mutation, audit and logging

- Status: `not_applicable: no application state changes; the check prints file names and rules only`

### Telemetry contract and privacy

- Status: `not_applicable: no telemetry; the check makes no network request`

### Operational safety

- Status: `confirmed` (requester, 2026-12-18)
- A wrong rule could block every merge. Decision: land the check only once it passes on the whole
  repository. Removing one CI step turns it off.

## Probe findings

- `.github/workflows/ci.yml` — no step reads `specs/`; `runtime-smoke` has `fetch-depth: 0`.
- `specs/README.md` — the archive gate is precise enough to check, except "no stale reference".
- 44 archived specs — all files, fields, dates and INDEX rows are in order; 18 have unticked boxes.
- `documentation-cleanup`, named by commit `27346ff`, has no spec folder. Only new commits are
  checked, so history is not affected.

## Rejected alternatives

| Option | Why not |
|---|---|
| A new CI job | It would need a change to branch protection on two branches |
| A local Git hook | Each clone has to install it, and it can be skipped |
| Waiting for Spec Kit | Its commands guide an agent; our approval and evidence rules still need a check |
| Ticking the old boxes | It would record evidence that does not exist |

## Impact analysis

- Changed: CI, the spec rules and spec files. No application code.
- Risk: the check is too strict for a valid spec. Its tests cover valid and invalid examples.

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-18 | Fix the current process first, then move to Spec Kit in a separate spec | Requester's decision |
| 2026-12-18 | 20 exceptions instead of 18 | Two more old specs have no checkable criteria or no verification record |
| 2026-12-18 | Commits are checked in pull requests, not on pushes | A pushed commit on a protected branch can no longer be corrected |
| 2026-12-18 | `observability-gaps-plan` back to `draft` | Nothing was built and all five blocking decisions were pending |
| 2026-12-18 | Approved with the recommended answers | Requester's decision |

## Rules consulted

- `CLAUDE.md`
- `specs/README.md`
