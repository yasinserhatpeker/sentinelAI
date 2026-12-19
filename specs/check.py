#!/usr/bin/env python3
"""Check the specs against the rules in .specify/memory/constitution.md.

    python3 specs/check.py                          every spec and the index
    python3 specs/check.py --commits <base>..<head>  also the commits of that range

A spec is one of three layouts: requirements.md + design.md + tasks.md, a light spec.md, or the
GitHub Spec Kit files spec.md + plan.md + tasks.md (blocking decisions in plan.md).

Prints every problem and exits with 1 when there is one. Standard library only.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

FULL_FILES = ("requirements.md", "design.md", "tasks.md")
LIGHT_FILE = "spec.md"
KIT_FILES = ("spec.md", "plan.md", "tasks.md")  # GitHub Spec Kit; gates live in plan.md
FIELDS = ("slug", "title", "author", "area", "status", "created", "updated")
MAIN_FIELDS = ("branches", "verification")  # requirements.md and spec.md only
STATUSES = ("draft", "active", "done")
DECISIONS = ("Data ownership and retention", "Authentication and query visibility", "Mutation, audit and logging",
             "Telemetry contract and privacy", "Operational safety")
LIGHT_STATEMENT = "None of the five blocking decisions applies."
NOT_SPECS = ("archive", "current")  # and names that start with _ or .

# Specs archived before this check existed. They stay as they are: ticking a box now would claim
# a test nobody ran. Never add a new spec here.
OLD_EXCEPTIONS: dict[str, set[str]] = {
    "research-system-design": {"boxes", "criteria", "decisions", "record"},
    "ci-pipeline": {"boxes"},
    "demo-telemetry-foundation": {"boxes"},
    "auth-super-admin-login": {"boxes"},
    "dashboard-foundation": {"boxes"},
    "demo-microservices": {"boxes"},
    "service-dependency-workflow": {"boxes"},
    "anomaly-detection-fault-experiments": {"record"},
    "anomaly-hardening-real-data-readiness": {"boxes"},
    "incident-correlation-root-cause": {"boxes"},
    "isolation-forest-external-validation": {"boxes"},
    "operator-incident-access": {"boxes"},
    "reliable-observability-model-review": {"criteria", "decisions"},
    "public-landing-page": {"boxes"},
    "auth-transition-and-skeletons": {"boxes"},
    "dashboard-dark-theme": {"boxes"},
    "dashboard-redesign": {"boxes"},
    "dashboard-sentinel-design": {"boxes"},
    "llm-provider-retry": {"boxes"},
    "otlp-ingestion": {"boxes"},
}

BOX = re.compile(r"^\s*- \[([ x~])\] (.*(?:\n[ \t]+(?!- \[).*\S.*)*)", re.M)
DATE = re.compile(r"\d{4}-\d{2}-\d{2} \d{2}:\d{2}")
ARCHIVE_NAME = re.compile(r"(\d{4}-\d{2}-\d{2})-(.+)")


def front_matter(text: str) -> dict[str, str]:
    match = re.match(r"---\n(.*?)\n---\n", text, re.S)
    return dict(re.findall(r"^(\w+):[ \t]*(.*?)[ \t]*$", match[1], re.M)) if match else {}


def decision_status(design: str, name: str) -> str:
    section = re.search(rf"^#+ {re.escape(name)}[^\n]*\n(.*?)(?=^#+ |\Z)", design, re.M | re.S)
    status = re.search(r"^(?:- Status:\s*)?`?(confirmed|pending|not_applicable(?=`? — \S|: *[^`\s]))", section[1], re.M) if section else None
    return status[1] if status else "missing"


def check_spec(folder: Path, archived: bool) -> list[tuple[str, str]]:
    """(rule, message) for every problem of one spec."""

    problems: list[tuple[str, str]] = []
    named = ARCHIVE_NAME.fullmatch(folder.name) if archived else None
    if archived and named is None:
        return [("name", "the archive folder is not named YYYY-MM-DD-<slug>")]
    slug = named[2] if named else folder.name

    head = front_matter((folder / LIGHT_FILE).read_text(encoding="utf-8")) if (folder / LIGHT_FILE).exists() else {}
    light = bool(head) and head.get("verification") == "light"
    kit = not light and ((folder / "plan.md").exists() or bool(head))
    if light and any((folder / name).exists() for name in ("plan.md",) + FULL_FILES):
        problems.append(("files", f"has both a light {LIGHT_FILE} and plan.md or files of a full spec"))
    elif kit and any((folder / name).exists() for name in ("requirements.md", "design.md")):
        problems.append(("files", "has files of both a Spec Kit spec and a full spec"))
    names = (LIGHT_FILE,) if light else KIT_FILES if kit else FULL_FILES
    if kit and head.get("status") == "draft":
        names = tuple(name for name in KIT_FILES if name == LIGHT_FILE or (folder / name).exists())  # before /speckit-plan
    texts = {name: (folder / name).read_text(encoding="utf-8") for name in names if (folder / name).exists()}
    problems += [("files", f"{name} is missing") for name in names if name not in texts]
    if len(texts) < len(names):
        return problems

    statuses = set()
    for name, text in texts.items():
        fields = front_matter(text)
        required = FIELDS + (MAIN_FIELDS if name in ("requirements.md", LIGHT_FILE) else ())
        missing = [field for field in required if not fields.get(field)]
        if missing:
            problems.append(("fields", f"{name} has no {', '.join(missing)}"))
        if fields.get("slug", slug) != slug:
            problems.append(("slug", f"{name} says slug {fields['slug']}"))
        problems += [("dates", f"{name}: {field} is not YYYY-MM-DD HH:mm") for field in ("created", "updated")
                     if fields.get(field) and not DATE.fullmatch(fields[field])]
        statuses.add(fields.get("status", ""))
    if len(statuses) > 1:
        problems.append(("status", "its files have different statuses"))
    status = statuses.pop() if len(statuses) == 1 else ""
    if status and status not in STATUSES:
        problems.append(("status", f"{status} is not a status"))
    if archived and status != "done":
        problems.append(("status", "is archived but not done"))
    if not archived and status == "done":
        problems.append(("status", "is done but not archived"))

    main, design, tasks = (texts.get(name, "") for name in ((LIGHT_FILE,) * 3 if light else KIT_FILES if kit else names))
    criteria = re.search(r"^## Acceptance criteria[^\n]*\n(.*?)(?=^## |\Z)", main, re.M | re.S)
    boxes = BOX.findall(criteria[1]) if criteria else []
    if not boxes:
        problems.append(("criteria", "has no acceptance criteria with checkboxes"))

    if kit and LIGHT_STATEMENT in " ".join(main.split()):
        problems.append(("decisions", f'is a full spec but still states "{LIGHT_STATEMENT}" Remove it, or set verification: light'))
    if light:
        if LIGHT_STATEMENT not in " ".join(main.split()):
            problems.append(("decisions", f'does not state "{LIGHT_STATEMENT}" A spec that needs one uses the three files'))
    elif status != "draft":
        undecided = [name for name in DECISIONS if decision_status(design, name) not in ("confirmed", "not_applicable")]
        if undecided:
            problems.append(("decisions", f"blocking decisions not made: {'; '.join(undecided)}"))

    if archived:
        everything = BOX.findall("\n".join(dict.fromkeys((main, tasks))))
        open_boxes = sum(mark == " " for mark, _ in everything)
        if open_boxes:
            problems.append(("boxes", f"is archived with {open_boxes} unticked box(es)"))
        if any(mark == "~" and "`auto:" in text for mark, text in everything):
            problems.append(("waiver", "waives an automatic criterion"))
        if not re.search(r"`?(?:auto|manual)[:`]", record_of(tasks)):
            problems.append(("record", "has no verification record"))
        unchecked = [path.name for path in sorted((folder / "checklists").glob("*.md"))
                     if re.search(r"^\s*- \[ \]", path.read_text(encoding="utf-8"), re.M)]
        if unchecked:
            problems.append(("checklists", f"is archived with unchecked items in checklists/{', checklists/'.join(unchecked)}"))
    return problems


def record_of(tasks: str) -> str:
    """The text from the verification heading to the end of its section."""

    match = re.search(r"^(#+) [^\n]*Verif[^\n]*\n(.*?)(?=^#{1,2} |\Z)", tasks, re.M | re.S | re.I)
    return match[2] if match else ""


def index_rows(text: str) -> list[dict[str, str]]:
    rows = []
    for line in text.splitlines():
        cells = [cell.strip() for cell in line.strip().strip("|").split(" | ")]
        if line.startswith("|") and len(cells) >= 7 and cells[0] not in ("slug", "---"):
            rows.append({"slug": cells[0], "status": cells[-3], "location": cells[-1]})
    return rows


def check_index(root: Path, specs: dict[str, tuple[Path, str]]) -> list[str]:
    problems, seen = [], {}
    for row in index_rows((root / "INDEX.md").read_text(encoding="utf-8")):
        seen.setdefault(row["slug"], []).append(row)
    for slug, (folder, status) in specs.items():
        rows = seen.pop(slug, [])
        if len(rows) != 1:
            problems.append(f"INDEX.md: {slug} has {len(rows)} rows, expected 1")
            continue
        location = f"specs/{folder.relative_to(root).as_posix()}/"
        if rows[0]["location"] != location:
            problems.append(f"INDEX.md: {slug} points to {rows[0]['location']}, expected {location}")
        if status and rows[0]["status"] != status:
            problems.append(f"INDEX.md: {slug} is {rows[0]['status']}, its files say {status}")
    return problems + [f"INDEX.md: {slug} has no folder" for slug in seen]


def check_specs(root: Path, exceptions: dict[str, set[str]]) -> tuple[list[str], set[str]]:
    """Problems of the whole folder, and every known slug."""

    problems, specs = [], {}
    folders = [(path, False) for path in sorted(root.iterdir())
               if path.is_dir() and path.name not in NOT_SPECS and path.name[0] not in "_."]
    if (root / "archive").is_dir():
        folders += [(path, True) for path in sorted((root / "archive").iterdir()) if path.is_dir()]
    unused = {slug: set(rules) for slug, rules in exceptions.items()}
    for folder, archived in folders:
        named = ARCHIVE_NAME.fullmatch(folder.name) if archived else None
        slug = named[2] if named else folder.name
        if slug in specs:
            problems.append(f"{slug}: has more than one folder")
        main = next((folder / name for name in (LIGHT_FILE, "requirements.md") if (folder / name).exists()), None)
        specs[slug] = (folder, front_matter(main.read_text(encoding="utf-8")).get("status", "") if main else "")
        for rule, message in check_spec(folder, archived):
            if archived and rule in exceptions.get(slug, ()):
                unused[slug].discard(rule)
            else:
                problems.append(f"{folder.relative_to(root).as_posix()}: {message}")
    problems += [f"check.py: {slug} no longer needs the exception {rule}" for slug, rules in unused.items() for rule in sorted(rules)]
    return problems + check_index(root, specs), set(specs)


def check_trailer(value: str, slugs: set[str]) -> str:
    """Why this Spec trailer is not accepted; empty when it is."""

    names = [name.strip() for name in value.split("\n") if name.strip()]
    if not names:
        return "names no spec; add a line such as `Spec: <slug>` or `Spec: none (<reason>)`"
    for name in names:
        if name.startswith("none"):
            if not re.fullmatch(r"none \(\S.*\)", name):
                return "says `none` without a reason in brackets"
        elif name not in slugs:
            return f"names {name}, which is not a spec"
    return ""


def check_commits(revisions: str, slugs: set[str]) -> list[str]:
    output = subprocess.run(
        ["git", "log", "--no-merges", "-z", "--format=%h%x1f%s%x1f%(trailers:key=Spec,valueonly)", "--end-of-options", revisions, "--"],
        check=True, capture_output=True, text=True).stdout
    problems = []
    for commit in filter(None, output.split("\0")):
        short, subject, trailer = commit.split("\x1f")
        reason = check_trailer(trailer, slugs)
        if reason:
            problems.append(f'commit {short} "{subject}" {reason}')
    return problems


def main(arguments: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check the specs against .specify/memory/constitution.md.")
    parser.add_argument("--commits", metavar="BASE..HEAD", help="also check the Spec line of these commits")
    options = parser.parse_args(arguments)
    problems, slugs = check_specs(Path(__file__).resolve().parent, OLD_EXCEPTIONS)
    if options.commits:
        problems += check_commits(options.commits, slugs)
    for problem in problems:
        print(problem)
    print(f"{len(problems)} problem(s)." if problems else f"{len(slugs)} specs follow the rules.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
