---
slug: fault-watchdog-secret
title: Fault watchdog gets its control secret and survives one failed stop
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-13 09:40
updated: 2026-12-13 09:40
---

# Design — Fault watchdog gets its control secret and survives one failed stop

## Approach

1. `docker-compose.yml`: add `SENTINEL_FAULT_CONTROL_SECRET: ${SENTINEL_FAULT_CONTROL_SECRET:-}`
   to `worker`. `beat` only schedules tasks and never calls `_send_control`, so it is
   unchanged. Demo-service workers (`orders-worker` etc.) consume only their own queues and
   already get `FAULT_CONTROL_SECRET` through the shared anchor.
2. `recover_expired_experiments`: wrap the expired-branch `stop_experiment` call in
   `try/except RuntimeError`, log a warning (`fault_watchdog_stop_failed`, experiment ID,
   error code) and `continue` without counting it. `stop_experiment` is
   `@transaction.atomic`, so a failure rolls back only that experiment's lock.
   `complete_expired_recoveries` still runs at the end.

## Blocking decisions

### Data ownership and retention

- Status: `not_applicable: no model, retention or data-scope change`
- Migration required: no

### Authentication and query visibility

- Status: `not_applicable: no endpoint or query change`

### Mutation, audit and logging

- Status: `confirmed`
- State-changing paths: unchanged transitions; one failed stop no longer prevents others.
- Audit and safe logging decision: the warning carries only experiment ID and the error
  code string; no secret, URL or payload.

### Telemetry contract and privacy

- Status: `not_applicable: no telemetry schema or egress change`

### Operational safety

- Status: `confirmed`
- The secret is read from `.env` only, empty default, never committed. Fault control stays
  limited to the local demo targets. Retry is the next 30 s tick; rollback is reverting
  the commit and recreating `worker`.

## Probe findings

- `docker-compose.yml` — `api` and `otel-collector` have the secret; `worker` and `beat` do not.
- `backend/sentinel/faults/orchestration.py` — `_send_control` raises
  `fault_control_unavailable` for a secret shorter than 32 characters; the expired branch
  of `recover_expired_experiments` has no handler.

## Rejected alternatives

| Option | Why not |
|---|---|
| Mark failed expired stops as `recovering` without a stop call | Records a stop the service never acknowledged (open question 1) |
| Add the secret to `beat` too | Beat never sends control requests; least privilege |

## API and data contract

- No API, schema or contract change.

## Impact analysis

- Changed: worker environment, watchdog error handling.
- Possibly affected: the worker container must be recreated to pick up the variable.
- Risk: low.
- Recommendation: recreate `worker` after merge.

## Decision log

| Date | Decision | Why |
|---|---|---|
| 2026-12-13 | Secret on `worker` only | Only the worker runs the watchdog |

## Rules consulted

- `CLAUDE.md`, `specs/README.md`, `backend/.ai/testing.md`
