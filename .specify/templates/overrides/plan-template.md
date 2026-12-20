---
slug: <slug, same as the folder name>
title: <Title>
author: <human requester, never an agent>
area: <backend | frontend | platform | telemetry | ml | ci>
status: draft
created: <YYYY-MM-DD HH:mm, local time>
updated: <YYYY-MM-DD HH:mm, local time>
---

# Implementation Plan: [FEATURE]

**Date**: [DATE] | **Spec**: [spec.md](./spec.md)

**Note**: This template is filled in by the `/speckit-plan` command; its definition describes the execution workflow.

## Summary

[Extract from feature spec: primary requirement + technical approach from research]

## Technical Context

<!--
  ACTION REQUIRED: Replace the content in this section with the technical details
  for the project. The structure here is presented in advisory capacity to guide
  the iteration process.
-->

**Language/Version**: [e.g., Python 3.11, Swift 5.9, Rust 1.75 or NEEDS CLARIFICATION]

**Primary Dependencies**: [e.g., FastAPI, UIKit, LLVM or NEEDS CLARIFICATION]

**Storage**: [if applicable, e.g., PostgreSQL, CoreData, files or N/A]

**Testing**: [e.g., pytest, XCTest, cargo test or NEEDS CLARIFICATION]

**Target Platform**: [e.g., Linux server, iOS 15+, WASM or NEEDS CLARIFICATION]

**Project Type**: [e.g., library/cli/web-service/mobile-app/compiler/desktop-app or NEEDS CLARIFICATION]

**Performance Goals**: [domain-specific, e.g., 1000 req/s, 10k lines/sec, 60 fps or NEEDS CLARIFICATION]

**Constraints**: [domain-specific, e.g., <200ms p95, <100MB memory, offline-capable or NEEDS CLARIFICATION]

**Scale/Scope**: [domain-specific, e.g., 10k users, 1M LOC, 50 screens or NEEDS CLARIFICATION]

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

[Gates determined based on constitution file]

## Blocking decisions

<!--
  Constitution, principle III. Each is `confirmed`, `pending` or `not_applicable: <reason>`.
  Any applicable `pending` blocks implementation. Never infer one from a file name or
  neighbouring code; write an `assumption:` or an open question instead.
-->

### Data ownership and retention

- Status: `pending`
- Scope, source and retention/deletion behaviour:
- Migration required: yes / no (generated only outside the source tree; never committed or pushed)

### Authentication and query visibility

- Status: `pending`
- Access mode and scope:
- Denial behaviour:

### Mutation, audit and logging

- Status: `pending`
- State-changing paths:
- Audit and safe logging decision:

### Telemetry contract and privacy

- Status: `pending`
- Schema/version and cardinality controls:
- Redaction and external-egress decision:

### Operational safety

- Status: `pending`
- Retry/idempotency, fault-injection controls and rollback:

## Rules consulted

- `CLAUDE.md`, `.specify/memory/constitution.md`
- [applicable `backend/.ai/` and `frontend/.ai/` files]

## Probe findings

- `[path]` — [what the current code does that matters here]

## Affected areas

| Area | Planned change |
|---|---|
| [path] | [change] |

## API and data contract

- Endpoint(s): [method and path, or N/A]
- Event/schema fields: [fields and version, or N/A]
- Query parameters and response shape: [or N/A]
- Compatibility: [what existing clients see]

## Impact analysis

- Changed:
- Possibly affected:
- Risk:
- Recommendation:

## Project Structure

### Documentation (this feature)

```text
specs/<slug>/
├── plan.md              # This file (/speckit-plan command output)
├── research.md          # Phase 0 output (/speckit-plan command)
├── data-model.md        # Phase 1 output (/speckit-plan command)
├── quickstart.md        # Phase 1 output (/speckit-plan command)
├── contracts/           # Phase 1 output (/speckit-plan command)
└── tasks.md             # Phase 2 output (/speckit-tasks command - NOT created by /speckit-plan)
```

### Source Code (repository root)
<!--
  ACTION REQUIRED: Replace the placeholder tree below with the concrete layout
  for this feature. Delete unused options and expand the chosen structure with
  real paths (e.g., apps/admin, packages/something). The delivered plan must
  not include Option labels.
-->

```text
# [REMOVE IF UNUSED] Option 1: Single project (DEFAULT)
src/
├── models/
├── services/
├── cli/
└── lib/

tests/
├── contract/
├── integration/
└── unit/

# [REMOVE IF UNUSED] Option 2: Web application (when "frontend" + "backend" detected)
backend/
├── src/
│   ├── models/
│   ├── services/
│   └── api/
└── tests/

frontend/
├── src/
│   ├── components/
│   ├── pages/
│   └── services/
└── tests/

# [REMOVE IF UNUSED] Option 3: Mobile + API (when "iOS/Android" detected)
api/
└── [same as backend above]

ios/ or android/
└── [platform-specific structure: feature modules, UI flows, platform tests]
```

**Structure Decision**: [Document the selected structure and reference the real
directories captured above]

## Rejected alternatives

| Option | Why not |
|---|---|
| [option] | [reason] |

## Decision log

| Date | Decision | Why |
|---|---|---|
| [YYYY-MM-DD] | [decision] | [reason] |

## Complexity Tracking

> **Fill ONLY if Constitution Check has violations that must be justified**

| Violation | Why Needed | Simpler Alternative Rejected Because |
|-----------|------------|-------------------------------------|
| [e.g., 4th project] | [current need] | [why 3 projects insufficient] |
| [e.g., Repository pattern] | [specific problem] | [why direct DB access insufficient] |
