"""Tests for scripts/check-skeleton.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check-skeleton.py"


def run_check(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, encoding="utf-8", errors="replace",
        timeout=60,
    )


def make_skill(root: Path, name: str = "sample-skill") -> Path:
    skill = root / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        f'---\nname: {name}\ndescription: >-\n  A sample skill.\nlicense: MIT\n'
        'metadata:\n  version: "0.1.0"\n---\n\n# Sample\n',
        encoding="utf-8",
    )
    (skill / "process").mkdir()
    return skill


HOUSEKEEPING = "# Housekeeping\n\n## Purpose\n\nClean.\n\n## Procedure\n\nSteps.\n\n## What Does Not Apply\n\nNothing.\n"


class CheckSkeletonTests(unittest.TestCase):
    def test_correct_file_passes(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "skill-housekeeping.md").write_text(
                HOUSEKEEPING, encoding="utf-8")
            result = run_check(str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("file=process/skill-housekeeping.md ok", result.stdout)

    def test_knowledge_transfer_skeleton_passes(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "knowledge-transfer.md").write_text(
                "# Knowledge Transfer\n\n"
                "## Purpose\n\nx\n\n## When This Applies\n\nx\n\n"
                "## Inputs\n\nx\n\n## Source Capture And Trust Boundary\n\nx\n\n"
                "## Extraction\n\nx\n\n## Verification And Reconciliation\n\nx\n\n"
                "## Adoption Plan\n\nx\n\n## Approval\n\nx\n\n## Apply\n\nx\n\n"
                "## Validate\n\nx\n\n## Report\n\nx\n\n## What Does Not Apply\n\nx\n",
                encoding="utf-8")
            result = run_check(str(skill))
            self.assertIn("file=process/knowledge-transfer.md ok", result.stdout)

    def test_context_usage_skeleton_passes(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "context-usage.md").write_text(
                "# Context Usage\n\n"
                "## Purpose\n\nx\n\n## Trigger\n\nx\n\n## Context Line\n\nx\n\n"
                "## Context Summary Table\n\nx\n\n## Counters\n\nx\n\n"
                "## Placement\n\nx\n\n## What Does Not Apply\n\nx\n",
                encoding="utf-8")
            result = run_check(str(skill))
            self.assertIn("file=process/context-usage.md ok", result.stdout)

    def test_absent_context_usage_reported(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            result = run_check(str(skill))
            self.assertIn("file=process/context-usage.md absent", result.stdout)

    def test_absent_file_reported(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            result = run_check(str(skill))
            self.assertIn("file=process/skill-activation.md absent", result.stdout)

    def test_missing_and_renamed_sections_reported(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "skill-housekeeping.md").write_text(
                "# Housekeeping\n\n## Purpose\n\nClean.\n\n## Procedures\n\nDo it.\n",
                encoding="utf-8")
            result = run_check(str(skill))
            self.assertIn("missing_section='What Does Not Apply'", result.stdout)
            self.assertIn("renamed_section want='Procedure' found='Procedures'",
                          result.stdout)

    def test_out_of_order_reported(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "skill-housekeeping.md").write_text(
                "# Housekeeping\n\n## Procedure\n\nSteps.\n\n## Purpose\n\nClean."
                "\n\n## What Does Not Apply\n\nNothing.\n",
                encoding="utf-8")
            result = run_check(str(skill))
            self.assertIn("out_of_order='Procedure'", result.stdout)

    def test_h3_sections_count(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "session-review.md").write_text(
                "# Review\n\n## Purpose\n\nx\n\n## Modes\n\nx\n\n## Procedure\n\n"
                "### Gather\n\nx\n\n### Findings\n\nx\n\n### Approval\n\nx\n\n"
                "### Apply\n\nx\n\n### Validate\n\nx\n\n## What Does Not Apply\n\nx\n\n"
                "## Relation To Maintenance Mode\n\nx\n",
                encoding="utf-8")
            result = run_check(str(skill))
            self.assertIn("file=process/session-review.md findings=1", result.stdout)
            self.assertIn("renamed_section", result.stdout)
            self.assertNotIn("missing_section='Gather'", result.stdout)

    def test_fenced_headings_ignored(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "skill-housekeeping.md").write_text(
                "# Housekeeping\n\n## Purpose\n\nClean.\n\n## Procedure\n\n"
                "Steps.\n\n## What Does Not Apply\n\nNothing.\n\n```\n## Fake\n```\n",
                encoding="utf-8")
            result = run_check(str(skill))
            self.assertIn("file=process/skill-housekeeping.md ok", result.stdout)

    def test_members_sweeps_collection(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "collection"
            root.mkdir()
            (root / "SKILL.md").write_text("# Index\n", encoding="utf-8")
            member = make_skill(root / "skills", "member-one")
            (member / "process" / "skill-housekeeping.md").write_text(
                HOUSEKEEPING, encoding="utf-8")
            result = run_check(str(root), "--members")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("skill=member-one", result.stdout)
            self.assertIn("file=process/skill-housekeeping.md ok", result.stdout)

    def test_missing_directory_fails(self) -> None:
        result = run_check("/nonexistent-skill-dir")
        self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
