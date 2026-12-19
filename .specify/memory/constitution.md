# SentinelAI Constitution

SentinelAI is a Django REST + Vue 3 monorepo that watches service telemetry, groups related
deviations into incidents and suggests where to look first. This constitution is the single
home of every spec rule. Specs are written with GitHub Spec Kit; the project's governance
(approval, blocking decisions, index, archive, automatic check) is kept around it. That is
the hybrid model.

Precedence: the security invariants of `CLAUDE.md` and this constitution come before copied
generic rules, Spec Kit's own defaults and the skills' instructions. Where a Spec Kit skill
says something different (a numbered folder, a git branch, starting implementation), this
file wins.

## Core Principles

### I. Spec before significant work

A spec is required before a new Django model, API endpoint, telemetry schema, ingestion
contract, Celery task, detector/correlation/LLM contract, OpenTelemetry configuration,
shared frontend service/store/type, route or screen, Docker, deployment or CI change. A
single-file isolated copy or documentation edit normally does not need one.

### II. Approval stop

An agent opens a spec as `draft`, reports decisions, assumptions, pending blocking decisions
and open questions, then stops and writes no application code. Only the requester's explicit
approval sets every file of the spec to `active`. `/speckit-implement` and
`/speckit-converge` run only on an `active` spec.

### III. Five blocking decisions

`plan.md` marks each decision `confirmed`, `pending` or `not_applicable: <reason>`. Any
applicable `pending` blocks implementation. A decision is never inferred from a file name or
neighbouring code; an unconfirmed one is written as an `assumption:` or an open question.

| Decision | What must be decided |
|---|---|
| Data ownership and retention | Scope, source, retention/deletion behaviour and migrations |
| Authentication and query visibility | Access mode, service/environment/time scope and denial behaviour |
| Mutation, audit and logging | State-changing paths, audit trail and safe log content |
| Telemetry contract and privacy | Schema/version, cardinality, redaction and external egress |
| Operational safety | Fault-injection controls, retry/idempotency and rollback |

### IV. Explicit scope, traceable and advisory analysis

- Tenant, service and environment scope are explicit on every telemetry and incident query.
- Ingestion endpoints validate payload shape, timestamps and event size; malformed data
  fails closed.
- Every detection and correlation decision is traceable to input event IDs, model or version
  and configuration.
- External LLM calls are off by default. When on, prompts contain redacted, bounded context,
  and model output is advisory and never an automatic authorization. Local LLM hosting,
  fine-tuning and self-managed model serving are out of scope.

### V. No customer code, minimal stored data

SentinelAI never receives or reads the code of the systems it watches. It stores only what
monitoring needs: measurements, not request bodies or personal data. Raw telemetry is kept
only as long as the documented retention policy allows.

## Security and data constraints

- Secrets live only in environment or secret-management systems, never in source, specs,
  fixtures or logs.
- Logs carry correlation IDs and bounded payloads, with no secrets or personal data.
- Specs never include credentials, tokens, raw production payloads, unredacted telemetry or
  personal data.
- Fault injection is limited to demo and test environments and cannot target production by
  default.
- Migration files never enter the codebase or GitHub. Agents may generate or import them
  for a local environment (for example `makemigrations` inside the api container, which
  writes to the `local_migrations` Docker volume), but never into the project folder on the
  host (worktrees included), where they would show up in the editor, and never commit or
  push them; `.gitignore` excludes `backend/*/migrations/[0-9]*.py`. A model
  change is recorded in `plan.md` and the verification record.
- Telemetry, incident and analysis contracts are explicit and versioned.

## Spec files

### Folder layout

```text
specs/
  <slug>/                            draft or active spec
  <slug>/checklists/                 Spec Kit quality checklists
  archive/YYYY-MM-DD-<slug>/         completed spec
  current/<area>.md                  how an area works today
  INDEX.md                           append-only index
  BACKLOG.md                         post-hotfix follow-up only
  check.py, test_check.py            automatic check of these rules
.specify/memory/constitution.md      this file
.specify/templates/overrides/        project templates used by the Spec Kit skills
```

Folders are named by slug, never numbered: always pass
`SPECIFY_FEATURE_DIRECTORY=specs/<slug>` to `/speckit-specify`. The slug is kebab-case and is
the same in the folder name, every file's frontmatter, the INDEX and the `Spec:` trailer.

### Shapes

| Shape | Files | When |
|---|---|---|
| Full | `spec.md`, `plan.md`, `tasks.md` (+ `checklists/`, and `research.md`, `data-model.md`, `contracts/`, `quickstart.md` when the plan needs them) | Default |
| Light | one `spec.md` (+ `checklists/`) | None of the five blocking decisions applies |
| Legacy | `requirements.md`, `design.md`, `tasks.md`, or a light `spec.md` | Specs opened before 2026-12-19 only; they close in their own format |

A light spec has no new or changed stored data, access, state change, telemetry or
operational risk, and states exactly "None of the five blocking decisions applies." It holds
its own Tasks and Verification record sections. Approval, criteria, verification and the
archive gate are the same as for a full spec. When a decision turns out to apply, it becomes
a full spec by running `/speckit-plan` and `/speckit-tasks`.

### Frontmatter and status

- Every file has `slug`, `title`, `author`, `area`, `status`, `created` and `updated`.
  `spec.md` (and legacy `requirements.md`) also has `branches` and `verification`
  (`full` or `light`).
- `author` is the human requester, never an agent.
- `area` is one of `backend`, `frontend`, `platform`, `telemetry`, `ml`, `ci`.
- Status progresses only `draft` → `active` → `done`, and all files of a spec share it.
- Dates are local time, `YYYY-MM-DD HH:mm`.

### Checkboxes and criteria

- `- [ ]` is pending, `- [x]` is verified, and `- [~]` is only for a manual criterion, with
  its reason, approver and date. An automatic criterion cannot be waived.
- Every acceptance criterion is tagged with how it is verified: `auto:test`, `auto:check`,
  `manual:api`, `manual:ui`, `manual:cli` and similar.
- A checked item in `checklists/` means the requirement text meets the item, not that code is
  done.

### Index and backlog

- `INDEX.md` is append-only and never regenerated. Add a row when a spec is created and edit
  that same row when its status or location changes. Columns: `slug`, `title`, `author`,
  `area`, `status`, `updated` (`DD/MM/YYYY HH:mm`), `location`.
- `BACKLOG.md` holds only work whose root cause is worth remembering but that could not get a
  spec at the time, typically a production hotfix. It is not a todo list; an empty backlog is
  healthy.

### Current-state pages

`current/<area>.md` says how an area works today, in about 100 lines, with links to the code.
It holds no history; archived specs do. Closing a spec updates the page of its area, if there
is one. A page is added when a spec of a new area closes, not for everything at once.

## Development workflow

### Lifecycle with Spec Kit

| Step | Skill | Rule |
|---|---|---|
| 1. Open | `/speckit-specify SPECIFY_FEATURE_DIRECTORY=specs/<slug> …` | Read the applicable `.ai/` rule files and the relevant source first. Status `draft`. Add the INDEX row. No application code. At most 3 clarification markers. |
| 2. Clarify | `/speckit-clarify` | Answers go into `spec.md` → Clarifications, with the date. |
| 3. Plan | `/speckit-plan` | `plan.md` records the five blocking decisions, the rules consulted, probe findings, affected areas, contracts and rejected alternatives. Skipped for a light spec. |
| 4. Tasks | `/speckit-tasks`, then `/speckit-analyze` | `tasks.md` starts with probe and baselines and ends with the verification record. `analyze` must report no critical issue. Skipped for a light spec, whose tasks are in `spec.md`. |
| 5. Approve | none | Report assumptions, open questions and pending decisions, and stop. Only the requester sets `active`. |
| 6. Implement | `/speckit-implement`, then `/speckit-converge` until it reports converged | Keep `tasks.md` current. A new decision goes into the decision log of `plan.md`. |
| 7. Verify | none | Run each `auto:*` criterion command and record its output, or a baseline limitation, in the verification record. Manual criteria stay pending until tested. |
| 8. Close | none | Only when the archive gate passes: status `done`, move to `archive/YYYY-MM-DD-<slug>/`, edit the INDEX row in place, update the current-state page. Otherwise move nothing. |

### Archive gate

Verified in the files themselves before a spec closes:

- No pending task remains in `tasks.md` (or in a light `spec.md`), and no unchecked item in
  `checklists/`.
- Every acceptance criterion is verified or has a valid manual waiver.
- All blocking decisions are confirmed or not applicable with a reason.
- No open `assumption:` remains.
- Open questions are `None.` or explicitly resolved with a date.
- Every `auto:*` command result is recorded in the verification record.
- No stale reference to a superseded decision remains.
- The current-state page of the area, if there is one, matches the result.

### Automatic check

```bash
python3 specs/check.py
python3 specs/check.py --commits origin/core-development..HEAD
python3 -m unittest discover -s specs
```

CI runs all three before the stack is built. The check covers files, fields, dates,
statuses, the index, blocking decisions, the archive gate and the `Spec:` line of each
commit. It cannot tell whether evidence is true or whether a reference is stale; the author
still checks those. `OLD_EXCEPTIONS` in `check.py` lists specs archived before the check;
never add a new one. Commits are checked in pull requests, where they can still be corrected.

### Git

- Branches are `feature/<topic>`, `fix/<topic>` or `chore/<topic>` from `core-development`,
  merged back by pull request. `core-development` goes to `main` only when the requester
  asks. `main` and `core-development` are protected. The Spec Kit git extension is not used.
- Commit subjects are English, `<type>: <short subject>`, with a `Spec: <slug>` trailer;
  work without a spec uses `Spec: none (<reason>)`. Commits are small, one topic each.
- Nothing is committed or pushed before the requester approves it.
- CI checks `backend`, `frontend` and `runtime-smoke` pass on both protected branches. The
  source branch is deleted after its pull request is merged.

### Dashboard language

Dashboard text is plain: no method, engine or detector names, and no filler or helper
sentences.

## Governance

This file changes through a spec, like any other process change. `CLAUDE.md` keeps the
security invariants and points here for the spec workflow; `specs/README.md` is a short map.
A Spec Kit upgrade is a spec of its own: `specify integration upgrade claude` refreshes the
skills and unchanged scripts and templates, and leaves `specs/`, this file and the overrides
alone.

**Version**: 2.0.1 | **Ratified**: 2026-12-19 | **Last Amended**: 2026-12-19
