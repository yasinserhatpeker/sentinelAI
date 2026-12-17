---
slug: fault-watchdog-secret
title: Fault watchdog gets its control secret and survives one failed stop
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-13 09:40
updated: 2026-12-18 00:07
---

# Tasks — Fault watchdog gets its control secret and survives one failed stop

## Phase 0 — Probe and gates

- [x] Read applicable rules and reference implementation.
- [x] Record all blocking decisions in `design.md`.
- [x] Record verification baselines: on \`core-development\` (406acd2) the new test errors with \`RuntimeError: fault_control_unavailable\`.

## Phase 1 — Implement

- [x] Add `SENTINEL_FAULT_CONTROL_SECRET` to `worker` in `docker-compose.yml`.
- [x] Continue `recover_expired_experiments` past a failed expired stop, with a safe warning log.
- [x] Add a backend test for the partial-failure watchdog run.

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Compose config | `auto:check` | `docker compose --env-file .env.example config --quiet` OK; secret present on api, worker, otel-collector; 2026-12-13 |
| Watchdog partial failure | `auto:test` | `test_watchdog_continues_when_one_expired_stop_fails` OK (errors without the fix); 2026-12-13 |
| Backend suite | `auto:test` | `python manage.py test sentinel --settings=config.test_settings` with `.env.example`: 437 tests OK; 2026-12-13 |
| Worker logs after recreate | `manual:api` | pending: needs `worker` recreated with the secret in `.env` |

- [x] Record every automatic command result.
- [x] Confirm the commit trailer uses `Spec: fault-watchdog-secret`.

2026-12-18: checked again against the current code. Every test named in this record exists and passes. Backend 496 tests OK, frontend 289 tests OK, `vue-tsc --noEmit` exit 0.

**Still open:** the worker has run with the secret since 2026-12-13 without a `fault_control_unavailable` line, but
no experiment has expired since then.
