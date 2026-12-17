# specs/ — SentinelAI

Specs are concise English records for non-trivial SentinelAI work. A spec has
`requirements.md`, `design.md` and `tasks.md`, or one `spec.md` when it is light. Copy them
from `specs/_template/`; never edit the templates while working on a spec.

```text
specs/
  _template/                         reusable three-file starter, and light/spec.md
  <slug>/                             active draft or approved spec
  archive/YYYY-MM-DD-<slug>/          completed spec
  current/<area>.md                   how an area works today
  check.py, test_check.py             automatic check of these rules
  INDEX.md                            append-only index
  BACKLOG.md                          post-hotfix follow-up only
```

## When a spec is required

A spec is required before a new Django model, API endpoint, telemetry schema, ingestion
contract, Celery task, detector/correlation/LLM contract, OpenTelemetry configuration,
shared frontend service/store/type, route/screen, Docker or deployment/CI change. A
single-file isolated copy or documentation edit normally does not need one.

## Light spec

Work that needs a spec may use one `spec.md` when none of the five blocking decisions below
applies: no new or changed stored data, access, state change, telemetry or operational risk. The
file says so in one sentence, which the check looks for. Approval, criteria, verification and the
archive gate are the same. When a decision turns out to apply, move to the three files.

## Current-state pages

`current/<area>.md` says how an area works today, in about 100 lines, with links to the code. It
holds no history; archived specs do. Closing a spec updates the page of its area, if there is one.
Add a page when a spec of a new area closes, not for everything at once.

## Automatic check

```bash
python3 specs/check.py
python3 specs/check.py --commits origin/core-development..HEAD
python3 -m unittest discover -s specs
```

CI runs all three before the stack is built. The check covers files, fields, dates, statuses, the
index, blocking decisions, the archive gate and the `Spec:` line of each commit. It cannot tell
whether evidence is true or whether a reference is stale; the author still checks those.
`OLD_EXCEPTIONS` in `check.py` lists specs archived before the check. Never add a new one.
Commits are checked in pull requests, where they can still be corrected.

## Lifecycle

1. **Open.** Read applicable rules and relevant source first. Create `specs/<slug>/`
   from `_template/`, set `status: draft`, append an INDEX row and write no application code.
2. **Approve.** Report assumptions, open questions and pending blocking gates. Only the
   user's explicit approval changes every file of the spec to `status: active`.
3. **Implement.** Work only while the spec is active; keep `tasks.md` current.
4. **Verify.** Run each `auto:*` acceptance-criterion command and record output or a
   baseline limitation in `tasks.md` → Phase 2. Manual criteria stay pending until tested.
5. **Done.** Before archiving, inspect the archive gate below. If every check passes,
   set status to `done`, move the folder to `archive/YYYY-MM-DD-<slug>/` and edit its
   existing INDEX row in place. Otherwise move nothing.

Agents report migration requirements in the spec and verification record; they do not
generate or commit migration files. Local Docker development generates migrations per
environment outside the source tree.

## Frontmatter and status

Every file uses `slug`, `title`, `author`, `area`, `status`, `created` and `updated`.
`requirements.md` and `spec.md` also have `branches` and `verification`. `author` is the human requester,
never an agent. Status progresses only `draft` → `active` → `done`. Dates use local
`YYYY-MM-DD HH:mm` time. `INDEX.md` is append-only and never regenerated.

Use `- [ ]` for pending, `- [x]` for verified and `- [~]` only for a manual criterion
with its reason, approver and date. An automatic criterion cannot be waived.

## Blocking gates

`design.md` must mark each gate `confirmed`, `pending` or `not_applicable: <reason>`.
Any applicable `pending` gate blocks implementation.

| Gate | Decision required |
|---|---|
| Data ownership and retention | Scope, source, retention/deletion behaviour and migrations |
| Authentication and query visibility | Access mode, service/environment/time scope and denial behaviour |
| Mutation, audit and logging | State-changing paths, audit trail and safe log content |
| Telemetry contract and privacy | Schema/version, cardinality, redaction and external egress |
| Operational safety | Fault-injection controls, retry/idempotency and rollback |

Do not infer a gate from a file name or neighbouring code. Record an unconfirmed decision
as an `assumption:` or open question instead.

## Archive gate

Before closing a spec, verify all of the following in the files themselves:

- No pending task remains in `tasks.md`.
- Every acceptance criterion is verified or has a valid manual waiver.
- All blocking gates are confirmed or not applicable with a reason.
- No open `assumption:` remains.
- Open questions are `None.` or explicitly resolved with a date.
- Every `auto:*` command result is recorded in `tasks.md` → Phase 2.
- No stale reference to a superseded decision remains.
- The current-state page of the area, if there is one, matches the result.

## Git and secrets

Use an English commit subject and a `Spec: <slug>` trailer. Work without a spec uses
`Spec: none (<reason>)`, for example `Spec: none (fix a typo)`. Do not commit or push before
user approval. Specs must never include credentials, tokens, raw production payloads,
unredacted telemetry or personal data.
