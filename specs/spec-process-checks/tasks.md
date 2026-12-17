---
slug: spec-process-checks
title: Automatic spec checks, closed specs, a light spec and current-state pages
author: Yasin Serhat Peker
area: ci
status: active
created: 2026-12-18 00:02
updated: 2026-12-18 00:09
---

# Tasks — Automatic spec checks, closed specs, a light spec and current-state pages

## Phase 0 — Probe and gates

- [x] Measure the current specs, commits and CI.
- [x] Get approval, confirm the operational decision and resolve the open questions.

## Phase 1 — Implement

- [x] Check script with tests for valid and invalid examples.
- [x] Commit trailer check.
- [x] Light spec template and rules.
- [x] Re-check the remaining active specs; archive those with evidence, list the rest.
- [x] Current-state page for accounts and sign-in.
- [x] CI step, once the check passes on the whole repository.

## Phase 2 — Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Check script tests | `auto:test` | `python3 -m unittest discover -s specs`: 19 tests OK |
| Check on this repository | `auto:check` | `python3 specs/check.py`: 68 specs follow the rules |
| Remaining specs | `auto:check` | Evidence checked against backend 496 and frontend 289 tests, all OK; result below |
| CI checks | `auto:check` | pending, with the pull request |
| Current-state page | `manual:review` | pending, by the requester |

## Result of the re-check

Closed on 2026-12-18: `dashboard-saved-views-and-ownership`, `service-page-insights`,
`signup-password-rule`, `dashboard-landing-language`, `toast-notifications`,
`incident-page-evidence`, `memory-pressure-detection`.

| Open spec | What it needs | Kind |
|---|---|---|
| `final-evaluation` | Benchmark run, frozen holdouts and `results.md`, due 2026-12-24 | build |
| `fault-separation-analysis-accuracy` | New holdout, activation of the v3 models; LLM parts are off | build or drop |
| `fault-watchdog-secret` | One experiment that ends by itself | test |
| `presentation-ux-improvements` | The live notice during an experiment | test |
| `incident-signal-consistency` | Overview, service page and incident agree during an open incident | test |
| `dashboard-at-a-glance` | Phone bar with an open incident, English, reduced motion; accept patterns instead of 3:1 | test and decide |
| `landing-enterprise-redesign` | A look at the landing page and its keyboard use | test |
| `dashboard-ui-refresh` | Empty states on five pages | test |
| `social-sign-in` | A new account through GitHub; cards on desktop and phone | test |
| `workspace-roles-and-audit` | Team, history and join pages per role | test |
| `incident-notifications` | Real Slack and Teams message, pages per role; e-mail and webhook not started | test, build or drop |
| `oidc-single-sign-on` | A real company provider | test or drop |
| `demo-services-decoupling` | Moving the demo services to their own repository | build or drop |
| `enterprise-readiness` | Roadmap of eight items, three of them built | keep or drop |
| `observability-gaps-plan` (draft) | Five safety decisions before any code | decide or drop |
| `interactive-overview` (draft) | Approval | decide or drop |

- [ ] Record every automatic command result.
- [ ] Confirm the commit trailer uses `Spec: spec-process-checks`.
