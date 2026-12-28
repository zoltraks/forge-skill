"""Tests for scripts/sync-shared.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "sync-shared.py"

SHARED = "scripts/tool.py"


def run_sync(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, encoding="utf-8", errors="replace",
        timeout=60,
    )


def make_member(root: Path, name: str, content: bytes | None = b"shared\n") -> Path:
    member = root / "skills" / name
    member.mkdir(parents=True)
    (member / "SKILL.md").write_text(
        f'---\nname: {name}\ndescription: >-\n  A member.\n---\n# Member\n',
        encoding="utf-8")
    if content is not None:
        target = member / SHARED
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(content)
    return member


def make_collection(scratch: str) -> Path:
    root = Path(scratch) / "collection"
    root.mkdir()
    (root / "SKILL.md").write_text("# Index\n", encoding="utf-8")
    return root


class SyncSharedTests(unittest.TestCase):
    def test_identical_copies_report(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a")
            make_member(root, "member-b")
            result = run_sync(str(root), SHARED)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("identical=member-a", result.stdout)
            self.assertIn("drift=0", result.stdout)

    def test_drift_and_absence_report(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a")
            make_member(root, "member-b", b"shared\nextra line\n")
            make_member(root, "member-c", None)
            result = run_sync(str(root), SHARED, "--canonical", "member-a")
            self.assertIn("canonical=member-a", result.stdout)
            self.assertIn("differs=member-b +1/-0", result.stdout)
            self.assertIn("absent=member-c", result.stdout)
            self.assertIn("drift=2", result.stdout)

    def test_canonical_election_without_flag(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a")
            make_member(root, "member-b")
            make_member(root, "member-c", b"divergent\n")
            result = run_sync(str(root), SHARED)
            self.assertIn("canonical=member-a", result.stdout)

    def test_unknown_canonical_refuses(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a")
            result = run_sync(str(root), SHARED, "--canonical", "ghost")
            self.assertEqual(result.returncode, 1)
            self.assertIn("state=invalid", result.stdout)

    def test_sync_writes_differing_and_absent(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a")
            stale = make_member(root, "member-b", b"stale\n")
            make_member(root, "member-c", None)
            result = run_sync(str(root), SHARED,
                              "--canonical", "member-a", "--sync")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("differs=member-b", result.stdout)
            self.assertIn("synced", result.stdout)
            self.assertEqual((stale / SHARED).read_bytes(), b"shared\n")
            self.assertEqual(
                (root / "skills" / "member-c" / SHARED).read_bytes(), b"shared\n")
            after = run_sync(str(root), SHARED)
            self.assertIn("drift=0", after.stdout)

    def test_batch_paths_report_each_file(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            member = make_member(root, "member-a")
            other = member / "process" / "shared.md"
            other.parent.mkdir(parents=True, exist_ok=True)
            other.write_text("shared markdown\n", encoding="utf-8")
            make_member(root, "member-b")
            result = run_sync(str(root), SHARED, "process/shared.md")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertEqual(result.stdout.count("canonical=member-a"), 2)
            self.assertIn("file=scripts/tool.py", result.stdout)
            self.assertIn("file=process/shared.md", result.stdout)

    def test_member_specific_content_warns(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a", b"notes for the member-b package\n")
            make_member(root, "member-b")
            result = run_sync(str(root), SHARED)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("warning=", result.stdout)
            self.assertIn("member-b", result.stdout)
            self.assertIn("render per member", result.stdout)

    def test_template_markers_warn(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a", b"name: {{skill-name}}\n")
            make_member(root, "member-b")
            result = run_sync(str(root), SHARED)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("template markers", result.stdout)

    def test_member_agnostic_content_does_not_warn(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a")
            make_member(root, "member-b")
            result = run_sync(str(root), SHARED)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("warning=", result.stdout)

    def test_relpath_escape_refused(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            make_member(root, "member-a")
            result = run_sync(str(root), "../outside.py")
            self.assertEqual(result.returncode, 2)

    def test_no_members_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = make_collection(scratch)
            result = run_sync(str(root), SHARED)
            self.assertEqual(result.returncode, 1)


if __name__ == "__main__":
    unittest.main()
