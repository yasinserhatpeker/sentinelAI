---
slug: demo-services-decoupling
title: Move the demo microservices out of the product and connect them through public contracts
author: Yasin Serhat Peker
area: platform
status: active
created: 2026-12-11 11:55
updated: 2026-12-29 15:45
---

# Tasks — Move the demo microservices out of the product

## Phase 0 — Probe and gates

- [x] Map every product reference to the demo services (requirements, Problem table).
- [x] Decide the demo location (own repository) and its authentication (`.env` key) — user, 2026-12-11.
- [x] Answer the remaining open questions; confirm the gates in `design.md` (user approval, 2026-12-11).
- [ ] Check what a brand-new customer workspace sees before and after its first data (scores, models, empty states).
- [ ] Record baselines: backend, frontend and demo suites; a recorded demo feature window for the equality test.

## Working order (user, 2026-12-11)

Step by step, each step reviewed before the next:
1. Finish PR 1 (backend contracts): the remaining items below, then commit and PR.
2. Dashboard reads services and fault targets from the API (small PR).
3. Demo repository and the switch (Phase 2), after the holdout and frozen evaluation runs.

## Phase 1 — Backend contracts (PR 1, stack unchanged)

- [x] `ServiceDependency` (+ description), API, `load_service_map`, audit; features and the overview read the map; feature-equality test.
- [x] `FaultTarget`, per-target secret, demo-only registration; orchestration and serializer read targets.
- [x] Demo workspace bootstrap: ingestion key, service map, fault targets (`bootstrap_demo`).
- [x] Commands read services from the workspace (`local_services()`); `verify_fault_experiments` moves to the demo repository in Phase 2.
- [x] Remove `Order` endpoint, model, serializer, task and tests.
- [x] Dashboard: descriptions (service map), default service (first discovered) and fault choices (declared targets) from the API; unused demo traffic helper and its dev proxies removed; a test keeps demo service names out of `frontend/src` (2026-12-11).

- [x] Data boundary: OTLP forbidden-attribute tests; `dimensions` key allow-list (from current senders); model-field inventory test; no-upload test.
- [x] `docs/security/data-inventory.md`: every table and field, purpose, retention; what SentinelAI never receives.

Notes (2026-12-11): the service map also drives incident correlation and the analysis context (they had their own copy of the chain). Fault requests are signed with `SENTINEL_FAULT_CONTROL_SECRET` from the environment (no secret in the database). Refresh-token text is no longer stored and expired records are purged daily. The API is JSON-only. Before switching the live stack: add `SENTINEL_FAULT_CONTROL_SECRET` to `.env`, then run `load_service_map demo` and `load_fault_targets` with the demo files, then regenerate migrations locally (new: ServiceMapEntry, FaultTarget; removed: Order).
Working-order step 2 done on `feature/dashboard-service-map` (stacked on PR 1). The demo map's descriptions are Turkish, as the dashboard showed them; a description is shown as its owner wrote it, in one language.

## Phase 2 — Demo repository (PR 2 here + the new repository)

- [x] Create the private repository `yasinserhatpeker/sentinel-demo-shop` (2026-12-11, one commit; the older history stays here).
- [x] Demo repository: compose file, `.env.example`, map and target files, README, tests, CI (2026-12-11).
- [x] Demo repository: `sentinel/fault-scenarios.json` and its README lines are on the branch `feature/fault-scenarios`, with their own pull request (2026-12-29).
- [x] Demo services send with `SENTINEL_INGEST_KEY`; remove `DJANGO_SECRET_KEY` from them; remove the HMAC principal here.
- [x] Remove `demo-services/` and `workload/` from this repository; product compose defines only the product; `runtime-smoke` checks the product; demo tests leave the backend CI job.
- [x] Guard test: no demo service name in product code, compose, `.env.example` or the Collector file.
- [x] Docs: `connect-services.md` (customer path), `demo-system.md`, README, Collector and workload guides.
- [ ] Minimal example service configured only through `.env` with a new workspace key (manual check of the customer path).

## Phase 3 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Data boundary: forbidden OTLP attributes never stored; `dimensions` allow-list; no uploads | `auto:test` | `sentinel.tests.ingestion.test_data_boundary`, 2026-12-11 |
| Every model field inventoried | `auto:test` | `sentinel.tests.platform.test_data_inventory`, 2026-12-11 |
| Refresh-token text never stored; expired records purged | `auto:test` | `sentinel.tests.auth.test_token_storage`, 2026-12-11 |
| Service map rules, API, roles, audit, per project | `auto:test` | `sentinel.tests.workspaces.test_service_map`, 2026-12-11 |
| Demo features and incidents unchanged with the map | `auto:test` | feature, overview and incident suites pass with only the demo map seeded, 2026-12-11 |
| Fault targets: demo only, local URLs, env-secret signature | `auto:test` | `sentinel.tests.faults.test_fault_targets`, 2026-12-11 |
| `bootstrap_demo` | `auto:test` | `sentinel.tests.workspaces.test_bootstrap_demo`, 2026-12-11 |
| Dashboard names no monitored system | `auto:test` | `frontend/tests/workspace/no-monitored-system-names.test.ts`; frontend 164 OK, `vue-tsc` clean, 2026-12-11 |
| Suites (PR 1) | `auto:check` | backend 378 OK; demo-services 15 OK; frontend 166 OK, `vue-tsc` clean, 2026-12-11; CI pending |
| Shared-secret sign-in refused; project key accepted | `auto:test` | `sentinel.tests.ingestion.test_telemetry_ingestion`, 2026-12-29 |
| Product names, contains and runs no monitored system | `auto:test` | `sentinel.tests.platform.test_product_independence`, 2026-12-29 |
| Holdout scenarios read from a file and checked before a run | `auto:test` | `sentinel.tests.faults.test_fault_scenarios`, 2026-12-29 |
| Product runs alone; no shared secret or network; old signature and wrong key get 401 | `manual:api` | six product containers without the Docker socket; no shop container has `DJANGO_SECRET_KEY` or `JWT_SIGNING_KEY`, 2026-12-29 |
| Shop sends data with its own key | `manual:api` | five services over OTLP and direct ingestion, all requests 200 or 202, 2026-12-29 |
| Existing models score the new data without retraining | `manual:api` | Isolation Forest scored the first complete windows, 2026-12-29 |
| Fault across the two projects, end to end | `manual:api` | `high_latency` on `payments-api`, 12:30 to 12:36 UTC: flagged in both windows by Isolation Forest and the static thresholds, no other service flagged, one incident at 12:44:53 with root `payments-api`, resolved by itself at 13:00, 2026-12-29 |

Not checked yet: the minimal example service, the dashboard with the split stack (`manual:ui`, the
user's check), the other seven fault types across the two projects, and CI. After a long stop,
Median/MAD needs one hour of data before it scores.

The shop's Collector misses about one container CPU and memory reading in ten (Docker stats
timeouts). The old stack missed 5 to 25 percent in its last full hours, so the split did not cause it.

- [x] Switch the live stack. The user moved it ahead of the last evaluation run on 2026-12-29; the older images (`before-split`), a database backup and the old demo containers are kept for that run.
- [x] Confirm the commit trailer uses `Spec: demo-services-decoupling`.

2026-12-18: checked again against the current code. Every test named in this record exists and passes. Backend 496 tests OK, frontend 289 tests OK, `vue-tsc --noEmit` exit 0.

2026-12-29: phase 2 code is done on `feature/remove-demo-services`. **Still open:** the live checks listed above.
