# specs/ — SentinelAI

Specs are concise English records for non-trivial SentinelAI work. They are written with
[GitHub Spec Kit](https://github.com/github/spec-kit) in a hybrid model: Spec Kit's skills
write the files, and the project keeps its own governance around them (approval stop, five
blocking decisions, index, archive gate, automatic check).

**Every rule is in [`.specify/memory/constitution.md`](../.specify/memory/constitution.md).**
This page is only a map.

## Where things are

| What | Where |
|---|---|
| All spec rules: when a spec is needed, shapes, frontmatter, status, blocking decisions, lifecycle, archive gate, index, backlog, git | `.specify/memory/constitution.md` |
| Templates the skills use (our frontmatter, criteria, decisions, verification record) | `.specify/templates/overrides/` |
| Spec Kit skills for Claude Code | `.claude/skills/speckit-*` |
| Draft and active specs | `specs/<slug>/` |
| Closed specs | `specs/archive/YYYY-MM-DD-<slug>/` |
| How an area works today | `specs/current/<area>.md` |
| Append-only index | `specs/INDEX.md` |
| Post-hotfix follow-ups | `specs/BACKLOG.md` |
| Automatic check | `specs/check.py`, `specs/test_check.py` |

## Quick reference

```text
/speckit-specify SPECIFY_FEATURE_DIRECTORY=specs/<slug> <description>   draft spec.md
/speckit-clarify                                                        answers into spec.md
/speckit-plan                                                           plan.md, blocking decisions
/speckit-tasks, then /speckit-analyze                                   tasks.md, consistency report
— stop: only the requester sets the spec active —
/speckit-implement, then /speckit-converge                              code, ticked tasks
```

Always name the folder: without `SPECIFY_FEATURE_DIRECTORY` Spec Kit numbers it
(`specs/001-name/`). A light spec (`verification: light`) has only `spec.md` and skips plan
and tasks. Specs opened before 2026-12-19 keep their legacy files
(`requirements.md`, `design.md`, `tasks.md`) and close in that format.

```bash
python3 specs/check.py
python3 specs/check.py --commits origin/core-development..HEAD
python3 -m unittest discover -s specs
```

To install the Spec Kit CLI on a machine (only needed for upgrades):

```bash
uv tool install specify-cli --from git+https://github.com/github/spec-kit.git@v1.5.1
```
