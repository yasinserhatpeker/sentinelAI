---
slug: spec-kit-adoption
title: Write new specs with GitHub Spec Kit
author: Yasin Serhat Peker
area: ci
status: active
verification: light
created: 2026-12-19 09:10
updated: 2026-12-19 12:05
branches: chore/spec-kit-adoption → core-development
---

# Write new specs with GitHub Spec Kit

None of the five blocking decisions applies.

## Problem

Specs are written by hand from `specs/_template/` and kept honest by `specs/check.py` in CI.
The requester wants to move to GitHub Spec Kit (`github/spec-kit`, v1.5.1, released
2026-12-15). Its commands guide an agent through spec, clarifying questions, plan, tasks,
a cross-file consistency check and implementation. Our files are written freehand.

Spec Kit's own layout does not fit the current rules:

- A Spec Kit feature folder holds `spec.md`, `plan.md` and `tasks.md`. `check.py` reads
  `spec.md` as a light spec and rejects a folder that also has `tasks.md`.
- Its folders are numbered (`specs/001-name/`). Ours are named by slug, and
  `INDEX.md`, `Spec:` commit trailers and 51 archived specs refer to slugs.
- Its optional git extension creates branches named `001-name`. CLAUDE.md requires
  `feature/`, `fix/` and `chore/` branches from `core-development`.
- Its templates have no frontmatter, blocking gates, `draft → active → done` status,
  approval stop or archive gate.

## Approach

A hybrid model (requester decision, 2026-12-19). Spec Kit is where specs are written and
where every spec rule lives: all rules of `specs/README.md`, the old `specs/_template/`
files and the spec-related parts of `CLAUDE.md` move into the constitution and the template
overrides. The project's own governance stays as the hybrid layer around Spec Kit: the
approval stop, the five blocking decisions, the INDEX, the archive and its gate, current-state
pages, the backlog and `check.py` in CI. `specs/README.md` becomes a short map that points to
the constitution. Existing specs are not converted.

1. **Install, pinned.** `specify init --here --force --non-interactive --integration claude
   --script sh` with specify-cli pinned to `v1.5.1`, on this branch only. Commit `.specify/`
   and the generated Claude skills under `.claude/skills/`. The rest of `.claude/` (local
   settings, worktrees) stays untracked; `.gitignore` gets the exact entries.
2. **No git extension.** Branches stay `feature/`, `fix/` and `chore/<topic>`. The active
   spec is chosen through `.specify/feature.json` or `SPECIFY_FEATURE_DIRECTORY`, which
   Spec Kit already uses instead of the branch name.
3. **Folder names stay slugs.** New specs live in `specs/<slug>/`, not `specs/001-<slug>/`,
   so INDEX rows, trailers and archive paths keep working. If Spec Kit's scripts cannot be
   told this through an override, numbered folders are accepted and the slug is everything
   after the number (open question 1).
4. **Constitution.** `.specify/memory/constitution.md` holds the rules that today live in
   `CLAUDE.md` → "Security and reliability invariants" and in `specs/README.md`:
   - the five blocking gates;
   - the approval stop before implementation;
   - migration files never in the codebase or GitHub;
   - no secrets, payloads or personal data in specs;
   - external LLM output is advisory only;
   - fault injection is limited to demo and test environments;
   - plain UI language.

   It states only rules that are already true. `CLAUDE.md` and `specs/README.md` point to it.
5. **Template overrides** in `.specify/templates/overrides/`:
   - `spec.md` gets our frontmatter (`slug`, `title`, `author`, `area`, `status`, `created`,
     `updated`, `branches`, `verification`) and an acceptance-criteria list with
     `auto:*` and `manual:*` tags.
   - `plan.md` gets the blocking-gate table.
   - `tasks.md` keeps Spec Kit's phases and adds a final "Verification record" phase.
6. **Command mapping in `specs/README.md`:**

   | Step | Today | With Spec Kit |
   |---|---|---|
   | Open | copy `_template/` | `/speckit.specify`, then `/speckit.clarify` |
   | Design | write `design.md` | `/speckit.plan` |
   | Tasks | write `tasks.md` | `/speckit.tasks`, then `/speckit.analyze` |
   | Approve | requester says so | unchanged; the agent stops after `analyze` |
   | Implement | work through tasks | `/speckit.implement`, then `/speckit.converge` |
   | Archive | archive gate | unchanged |

7. **`check.py`** accepts a third layout: `spec.md` + `plan.md` + `tasks.md`. It reads
   frontmatter from `spec.md` and gates from `plan.md`, and applies the same status, index,
   archive-gate and trailer checks. The light layout (a single `spec.md`) and the
   `requirements/design/tasks` layout stay valid for specs opened before this change.
   Tests in `test_check.py` cover all three layouts.
8. **Not converted.** The 51 archived specs and the specs open today keep their format and
   close under the current rules.

What stays the same:
- approval by the requester;
- the `Spec:` trailer;
- the append-only INDEX;
- the archive folder and archive gate;
- the CI step;
- branch names and merge targets.

## Acceptance criteria

- [x] The constitution holds every rule of the old `specs/README.md` and `specs/_template/`; a rule-by-rule table in this spec shows where each one went. → `manual:review`
- [ ] `specify version` in the repo reports v1.5.1, and `.specify/` plus the Claude skills are committed. → `manual:cli`
- [x] `python3 specs/check.py` passes on every existing spec, and on sample specs in the Spec Kit layout in `test_check.py`. → `auto:test`
- [x] `python3 -m unittest discover -s specs` covers the new layout: missing frontmatter, a pending blocking decision, files of two layouts mixed, a draft before the plan, an archived open task or checklist item, and valid cases. → `auto:test`
- [ ] One real small spec is opened with `/speckit.specify` → `/speckit.analyze`, passes `check.py` and stops for approval without any code change. → `manual:workflow`
- [ ] No branch named `NNN-…` is created, and `.claude/settings.local.json` and worktrees stay untracked. → `manual:git`
- [ ] CI `backend`, `frontend` and `runtime-smoke` pass on the pull request. → `auto:check`

## Tasks

- [x] Install specify-cli v1.5.1 and run `specify init --here` on this branch; review every created or changed file before staging.
- [x] Write the constitution from existing rules only.
- [x] Add the three template overrides.
- [x] Extend `check.py` and `test_check.py`.
- [x] Update `specs/README.md`, `CLAUDE.md` pointer and `.gitignore`.
- [ ] Take the first Spec Kit spec, `two-step-verification`, through clarify, plan, tasks and analyze to approval (open question 4). Opened with `/speckit-specify` on 2026-12-19; waiting for the requester's answers.
- [x] Move every rule of `specs/README.md` and `specs/_template/` into the constitution and overrides; `specs/README.md` becomes a map.
- [x] A light spec (one `spec.md`) can be written with `/speckit-specify` and is checked as light.
- [x] Remove `specs/_template/` once its content lives in the overrides.
- [ ] Record verification.

## Open questions

Resolved 2026-12-19 by the requester:

1. Folder names stay slugs: `specs/<slug>/`, no numbers.
2. The light single-file spec stays allowed, now written with `/speckit-specify` and `verification: light` (decision log, 2026-12-19).
3. Open specs finish in their current format; nothing is converted.
4. The first Spec Kit spec is two-step verification (2FA). It is opened as a draft and stops for approval; this spec does not implement it.
5. The generated Claude skills are committed to the repository.

## Rule map

Where each rule of the old framework lives now. `C` is `.specify/memory/constitution.md`.

| Old place | Rule | Now |
|---|---|---|
| README | Spec files, template copy | C → Spec files → Shapes; `.specify/templates/overrides/` |
| README | Folder layout | C → Folder layout; `specs/README.md` map |
| README | When a spec is required | C → Principle I |
| README | Light spec and its sentence | C → Shapes; spec override; `check.py` |
| README | Current-state pages | C → Current-state pages |
| README | Automatic check, CI, `OLD_EXCEPTIONS` | C → Automatic check |
| README | Lifecycle: open, approve, implement, verify, done | C → Principle II and Lifecycle with Spec Kit |
| README | Migration files never enter the codebase or GitHub (clarified 2026-12-19: agents may generate or import them outside the source tree) | C → Security and data constraints; plan and tasks overrides; `CLAUDE.md` |
| README | Frontmatter fields, `author` is human, status order, date format | C → Frontmatter and status; overrides |
| README | INDEX append-only, never regenerated | C → Index and backlog; INDEX header |
| README | `- [ ]`, `- [x]`, `- [~]`; no waiver for automatic criteria | C → Checkboxes and criteria |
| README | Five blocking gates, no inference, `assumption:` | C → Principle III; plan override |
| README | Archive gate (8 checks) | C → Archive gate, plus checklists |
| README | Commit subject, `Spec:` trailer, `none (<reason>)` | C → Git |
| README | No commit or push before approval; no secrets in specs | C → Git; Security and data constraints |
| `_template/requirements.md` | Problem; Scope In/Out/Preserved; criteria tags; affected areas; open questions | spec override (Problem, Scope, Acceptance criteria, Open questions); plan override (Affected areas) |
| `_template/design.md` | Approach; blocking decisions with sub-fields; probe findings; rejected alternatives; API and data contract; impact analysis; decision log; rules consulted | plan override (Summary, Blocking decisions, Probe findings, Rejected alternatives, API and data contract, Impact analysis, Decision log, Rules consulted) |
| `_template/tasks.md` | Phase 0 probe and gates; verification record; record results; confirm trailer | tasks override (Phase 0, Verification record) |
| `_template/light/spec.md` | Light statement; Problem; Approach; criteria; tasks; open questions; record | spec override (light comment, Tasks and Verification record sections) |
| BACKLOG | Post-hotfix entries only | C → Index and backlog |
| CLAUDE.md | Mandatory spec workflow, precedence | C → Principle I–II, preamble; `CLAUDE.md` points to C |
| CLAUDE.md | Security invariants | C → Principles IV–V, Security and data constraints (also kept in `CLAUDE.md`) |
| CLAUDE.md | Branches, protected branches, CI checks, delete merged branch | C → Git (also kept in `CLAUDE.md`) |

## Decision log

| Date | Decision |
|---|---|
| 2026-12-19 | Migration rule clarified by the requester: agents may generate or import migration files for a local environment, never in the project folder on the host (so they never appear in VS Code), and never commit or push them. Constitution 2.0.1 and `CLAUDE.md` updated. |
| 2026-12-19 | Hybrid model: all spec rules move into Spec Kit's constitution and overrides; the project keeps approval, gates, INDEX, archive, current-state pages, backlog and `check.py` (requester). |
| 2026-12-19 | specify-cli runs from a private virtual environment on this machine (uv is not installed); the README gives the `uv tool install` line for others. |
| 2026-12-19 | A Spec Kit spec is recognised by `plan.md` or a `checklists/` folder. A draft may have only `spec.md` and `checklists/`, because `/speckit-specify` stops for questions before the plan; an active or done one needs all three files. |
| 2026-12-19 | Archived Spec Kit specs may not keep unchecked items in `checklists/`. |
| 2026-12-19 | A light spec stays available under Spec Kit: `spec.md` with `verification: light`, the light sentence, and its own Tasks and Verification record; `check.py` tells light from full by that field. This supersedes the earlier answer to open question 2. |
| 2026-12-19 | `specs/_template/` is removed; its fields live in `.specify/templates/overrides/`. |

## Verification record

| Criterion | Tag | Evidence |
|---|---|---|
| Every rule moved | `manual:review` | Rule map below, checked against `git show origin/core-development:specs/README.md` and `specs/_template/`, 2026-12-19 12:05; requester review pending |
| specify-cli pinned and committed | `manual:cli` | `specify version`: CLI Version 1.5.1, 2026-12-19 10:40; files staged for commit, not yet committed |
| Existing specs still pass | `auto:test` | `python3 specs/check.py`: 73 specs follow the rules, 2026-12-19 12:05 |
| New layout tests | `auto:test` | `python3 -m unittest discover -s specs`: 31 tests OK (19 before), 2026-12-19 12:05 |
| First Spec Kit spec | `manual:workflow` | pending: `two-step-verification` opened as draft, waiting at clarify |
| Branches and untracked files | `manual:git` | branch `chore/spec-kit-adoption`; `git status -uall` lists only `.claude/skills/speckit-*`; `.claude/launch.json` and `.specify/feature.json` are ignored; `git diff --check` clean, 2026-12-19 10:45 |
| CI checks | `auto:check` | pending |
