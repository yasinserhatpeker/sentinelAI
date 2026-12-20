"""Tests for check.py. Run from the repository root: python3 -m unittest discover -s specs"""

import io
import subprocess
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import check

DECISIONS = "\n".join(f"### {name}\n\n- Status: `not_applicable: no change`\n" for name in check.DECISIONS)
LIGHT_TEXT = "None of the five blocking\ndecisions applies.\n\n## Acceptance criteria\n\n- [x] Works → `auto:test`\n\n## Verification record\n\n- `auto:test` OK\n"


def head(slug="demo", status="active", main=True, **changes):
    fields = {"slug": slug, "title": "T", "author": "A", "area": "ci", "status": status, "created": "2026-12-18 10:00", "updated": "2026-12-18 10:00"}
    if main:
        fields |= {"branches": "b", "verification": "full"}
    fields |= changes
    return "---\n" + "".join(f"{name}: {value}\n" for name, value in fields.items() if value is not None) + "---\n\n"


class CheckTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.rows = []

    def spec(self, slug="demo", status="active", archived=False, box="x", criteria="Works → `auto:test`", decisions=DECISIONS,
             record="| Works | `auto:test` | OK |", design_status=None, light=None, kit=False, **changes):
        place = f"archive/2026-12-18-{slug}" if archived else slug
        folder = self.root / place
        folder.mkdir(parents=True)
        if kit:
            (folder / "spec.md").write_text(head(slug, status, **changes) + f"## Acceptance criteria\n\n- [{box}] {criteria}\n")
            (folder / "plan.md").write_text(head(slug, design_status or status, main=False) + "## Blocking decisions\n\n" + decisions)
            (folder / "tasks.md").write_text(head(slug, status, main=False) + f"- [x] T001 Build\n\n## Verification record\n\n{record}\n")
            (folder / "checklists").mkdir()
            (folder / "checklists" / "requirements.md").write_text("- [x] No implementation details\n")
        elif light is not None:
            (folder / "spec.md").write_text(head(slug, status, **({"verification": "light"} | changes)) + light)
        else:
            (folder / "requirements.md").write_text(head(slug, status, **changes) + f"## Acceptance criteria\n\n- [{box}] {criteria}\n\n## Open questions\n")
            (folder / "design.md").write_text(head(slug, design_status or status, main=False) + decisions)
            (folder / "tasks.md").write_text(head(slug, status, main=False) + f"- [x] Build\n\n## Phase 2 — Verification record\n\n{record}\n")
        self.rows.append(f"| {slug} | T | A | ci | {status} | 18/12/2026 10:00 | specs/{place}/ |")
        return folder

    def problems(self, exceptions=None, rows=None):
        header = "| slug | title | author | area | status | updated | location |\n| --- | --- | --- | --- | --- | --- | --- |\n"
        (self.root / "INDEX.md").write_text(header + "\n".join(self.rows if rows is None else rows) + "\n")
        return check.check_specs(self.root, exceptions or {})[0]

    def assert_one(self, text, **options):
        problems = self.problems(**options)
        self.assertEqual(len(problems), 1, problems)
        self.assertIn(text, problems[0])

    def test_correct_specs_pass(self):
        self.spec("one", box=" ")
        self.spec("two", "done", archived=True)
        self.spec("three", "draft", decisions=DECISIONS.replace("not_applicable: no change", "pending"), box=" ")
        self.spec("four", light=LIGHT_TEXT)
        self.spec("five", "done", archived=True, light=LIGHT_TEXT)
        for name in ("_template", "__pycache__", "current"):
            (self.root / name).mkdir()
        self.assertEqual(self.problems(), [])

    def test_spec_kit_specs_pass(self):
        self.spec("six", kit=True, box=" ")
        self.spec("seven", "done", archived=True, kit=True)
        self.spec("eight", "draft", kit=True, decisions=DECISIONS.replace("not_applicable: no change", "pending"), box=" ")
        self.assertEqual(self.problems(), [])

    def test_spec_kit_draft_before_plan(self):
        folder = self.spec("eleven", "draft", kit=True, box=" ")
        (folder / "plan.md").unlink()
        (folder / "tasks.md").unlink()
        self.assertEqual(self.problems(), [])

    def test_spec_kit_active_needs_plan(self):
        (self.spec(kit=True) / "plan.md").unlink()
        self.assert_one("plan.md is missing")

    def test_spec_kit_light_spec_with_checklist(self):
        folder = self.spec("twelve", light=LIGHT_TEXT)
        (folder / "checklists").mkdir()
        (folder / "checklists" / "requirements.md").write_text("- [x] No implementation details\n")
        self.assertEqual(self.problems(), [])

    def test_full_spec_keeps_the_light_sentence(self):
        folder = self.spec(kit=True)
        (folder / "spec.md").write_text((folder / "spec.md").read_text() + "\nNone of the five blocking decisions applies.\n")
        self.assert_one("is a full spec but still states")

    def test_light_spec_with_a_plan(self):
        (self.spec(light=LIGHT_TEXT) / "plan.md").write_text(head(main=False) + DECISIONS)
        self.assert_one("has both a light spec.md and plan.md")

    def test_spec_kit_missing_tasks(self):
        (self.spec(kit=True) / "tasks.md").unlink()
        self.assert_one("tasks.md is missing")

    def test_spec_kit_missing_main_field(self):
        self.spec(kit=True, verification=None)
        self.assert_one("spec.md has no verification")

    def test_spec_kit_pending_decision_blocks_an_active_spec(self):
        self.spec(kit=True, decisions=DECISIONS.replace("not_applicable: no change", "pending", 1))
        self.assert_one("blocking decisions not made: Data ownership and retention")

    def test_spec_kit_mixed_with_full_files(self):
        (self.spec(kit=True) / "design.md").write_text(head(main=False) + DECISIONS)
        self.assert_one("both a Spec Kit spec and a full spec")

    def test_spec_kit_archived_with_open_task(self):
        folder = self.spec("nine", "done", archived=True, kit=True)
        (folder / "tasks.md").write_text(head("nine", "done", main=False) + "- [ ] T001 Build\n\n## Verification record\n\n| W | `auto:test` | OK |\n")
        self.assert_one("unticked box")

    def test_spec_kit_archived_with_open_checklist(self):
        folder = self.spec("ten", "done", archived=True, kit=True)
        (folder / "checklists" / "requirements.md").write_text("- [ ] No implementation details\n")
        self.assert_one("unchecked items in checklists/requirements.md")

    def test_missing_file(self):
        (self.spec() / "tasks.md").unlink()
        self.assert_one("tasks.md is missing")

    def test_missing_field(self):
        self.spec(branches=None)
        self.assert_one("requirements.md has no branches")

    def test_slug_differs_from_the_folder(self):
        self.spec().rename(self.root / "other")
        rows = [self.rows[0].replace("demo", "other")]
        self.assertEqual(len(self.problems(rows=rows)), 3)

    def test_different_statuses(self):
        self.spec(design_status="draft")
        self.assert_one("different statuses")

    def test_date_format(self):
        self.spec(updated="18.12.2026")
        self.assert_one("updated is not YYYY-MM-DD HH:mm")

    def test_no_checkable_criteria(self):
        folder = self.spec()
        (folder / "requirements.md").write_text(head() + "## Acceptance criteria\n\n1. Works\n")
        self.assert_one("no acceptance criteria with checkboxes")

    def test_index_row_missing_doubled_or_wrong(self):
        self.spec()
        row = self.rows[0]
        self.assert_one("has 0 rows", rows=[])
        self.assert_one("has 2 rows", rows=[row, row])
        self.assert_one("is done, its files say active", rows=[row.replace("| active |", "| done |")])
        self.assert_one("points to specs/elsewhere/", rows=[row.replace("specs/demo/", "specs/elsewhere/")])
        self.assert_one("ghost has no folder", rows=[row, row.replace("demo", "ghost")])

    def test_active_spec_needs_every_decision(self):
        self.spec("pending", decisions=DECISIONS.replace("not_applicable: no change", "pending", 1))
        self.spec("missing", decisions=DECISIONS.replace("### Operational safety", "### Something else"))
        self.spec("reason", decisions=DECISIONS.replace("not_applicable: no change", "not_applicable", 1))
        problems = self.problems()
        self.assertEqual(len(problems), 3, problems)
        self.assertTrue(all("blocking decisions not made" in problem for problem in problems))

    def test_done_and_archive_go_together(self):
        self.spec("early", "done")
        self.spec("late", "active", archived=True)
        self.assertEqual(sorted(problem.split(": ")[1] for problem in self.problems()), ["is archived but not done", "is done but not archived"])

    def test_archived_with_an_unticked_box(self):
        self.spec(status="done", archived=True, box=" ")
        self.assert_one("1 unticked box")

    def test_only_manual_criteria_can_be_waived(self):
        self.spec("manual", "done", archived=True, box="~", criteria="Looks right → `manual:ui`, waived by A on 2026-12-18")
        self.assertEqual(self.problems(), [])
        self.spec("auto", "done", archived=True, box="~", criteria="Works\n      → `auto:test`")
        self.assert_one("waives an automatic criterion")

    def test_archived_without_a_record(self):
        self.spec(status="done", archived=True, record="")
        self.assert_one("no verification record")

    def test_exceptions_cover_only_the_named_spec_and_must_be_needed(self):
        self.spec("old", "done", archived=True, box=" ")
        self.assertEqual(self.problems({"old": {"boxes"}}), [])
        self.assert_one("no longer needs the exception record", exceptions={"old": {"boxes", "record"}})
        self.spec("new", "done", archived=True, box=" ")
        self.assert_one("2026-12-18-new", exceptions={"old": {"boxes"}})

    def test_light_spec_is_refused_when_a_decision_applies(self):
        self.spec(light=LIGHT_TEXT.replace("None of", "One of"))
        self.assert_one("A spec that needs one uses the three files")

    def test_light_and_full_files_do_not_mix(self):
        (self.spec(light=LIGHT_TEXT) / "design.md").write_text("")
        self.assert_one("has both")

    def test_trailers(self):
        slugs = {"demo", "other"}
        for value in ("demo\n", "demo\nother\n", "none (fix a typo)\n"):
            self.assertEqual(check.check_trailer(value, slugs), "")
        self.assertIn("names no spec", check.check_trailer("", slugs))
        self.assertIn("ghost, which is not a spec", check.check_trailer("ghost\n", slugs))
        self.assertIn("without a reason", check.check_trailer("none\n", slugs))

    def test_commits_of_a_range_without_merges(self):
        def git(*arguments):
            identity = ("-c", "user.name=T", "-c", "user.email=t@example.com", "-c", "commit.gpgsign=false")
            subprocess.run(["git", "-C", str(self.root), *identity, *arguments], check=True, capture_output=True)

        git("init", "-b", "main")
        git("commit", "--allow-empty", "-m", "first, outside the range")
        git("tag", "base")
        git("switch", "-c", "side")
        git("commit", "--allow-empty", "-m", "good", "-m", "Spec: demo")
        git("commit", "--allow-empty", "-m", "bad")
        git("switch", "main")
        git("merge", "--no-ff", "side", "-m", "merge without a spec")
        real = subprocess.run
        with patch("check.subprocess.run", lambda command, **options: real(command, cwd=self.root, **options)):
            problems = check.check_commits("base..HEAD", {"demo"})
        self.assertEqual(len(problems), 1, problems)
        self.assertIn('"bad" names no spec', problems[0])

    def test_exit_code(self):
        with redirect_stdout(io.StringIO()) as output, patch("check.check_specs", return_value=(["demo: broken"], {"demo"})):
            self.assertEqual(check.main([]), 1)
        self.assertIn("demo: broken", output.getvalue())


if __name__ == "__main__":
    unittest.main()
