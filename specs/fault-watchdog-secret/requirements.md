---
slug: fault-watchdog-secret
title: Fault watchdog gets its control secret and survives one failed stop
author: Yasin Serhat Peker
area: platform
status: active
verification: full
created: 2026-12-13 09:40
updated: 2026-12-18 00:07
branches: core-development
---

# Fault watchdog gets its control secret and survives one failed stop

## Problem

On 2026-12-12 a fault experiment in the local demo stack stayed `active` all day and
blocked a new experiment on payments-api. The Celery `worker` service in
`docker-compose.yml` does not receive `SENTINEL_FAULT_CONTROL_SECRET` (the `api` does),
so `recover_expired_fault_experiments` (every 30 s) raises
`RuntimeError("fault_control_unavailable")` from `_send_control` on the first expired
experiment. The exception aborts the whole `recover_expired_experiments` loop, so no
expired experiment is ever stopped and `complete_expired_recoveries` never runs from the
watchdog.

## Scope

**In:** pass the secret to every Compose service that runs the watchdog task; make the
watchdog loop continue past a failed stop of an expired experiment; a backend test.

**Out:** changing the fault-control protocol, secret length rules, beat schedule or the
demo services' own secret wiring; restarting containers.

**Existing behaviour preserved:** a temporary status-check failure for a non-expired
experiment still leaves it `active`; a successful stop still moves it to `recovering`
with ground truth; the start path still completes elapsed recoveries.

## Acceptance criteria

- [x] The `worker` service receives `SENTINEL_FAULT_CONTROL_SECRET` from `.env` with the same empty default as `api`; `docker compose config` validates → `auto:check`
- [x] When stopping one expired experiment fails, the watchdog still stops the other expired experiments and completes elapsed recoveries in the same run → `auto:test`
- [x] The failed expired experiment stays `active` (retried next tick) and the failure is logged with the experiment ID and error code only → `auto:test`
- [x] `python manage.py test sentinel --settings=config.test_settings` passes → `auto:test`
- [ ] After a worker recreate, no `fault_control_unavailable` appears in worker logs every 30 s and an expired experiment leaves `active` → `manual:api`

## Affected areas

| Area | Planned change |
|---|---|
| `docker-compose.yml` | Add `SENTINEL_FAULT_CONTROL_SECRET` to `worker` |
| `backend/sentinel/faults/orchestration.py` | Catch `RuntimeError` per expired experiment in `recover_expired_experiments`, log, continue |
| `backend/sentinel/tests/faults/test_fault_experiments.py` | New watchdog test |

## Open questions

1. Resolved 2026-12-13 (spec approved as proposed): an expired experiment whose stop call
   fails stays `active` and is retried on the next tick.
