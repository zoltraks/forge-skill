"""Tests for scripts/check-references.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "check-references.py"


def run_check(root: Path) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(root)], capture_output=True,
                          encoding="utf-8", errors="replace", timeout=30)


def make_root(root: Path) -> Path:
    (root / "SKILL.md").write_text("# Skill\n", encoding="utf-8")
    (root / "README.md").write_text("# Readme\n", encoding="utf-8")
    return root


class CheckReferencesTests(unittest.TestCase):
    def test_templates_and_changelog_are_out_of_scope(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            (root / "templates").mkdir()
            (root / "templates" / "README.md").write_text(
                "`process/member-contract.md`\n", encoding="utf-8")
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n- `process/old-name.md`\n", encoding="utf-8")
            result = run_check(root)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_live_rule_reference_still_fails(self):
        with tempfile.TemporaryDirectory() as scratch:
            root = make_root(Path(scratch))
            (root / "process").mkdir()
            (root / "process" / "skill-maintenance.md").write_text(
                "Read `process/missing.md`.\n", encoding="utf-8")
            result = run_check(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("process/missing.md", result.stdout)


if __name__ == "__main__":
    unittest.main()
