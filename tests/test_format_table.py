"""Tests for scripts/format-table.py."""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parent.parent / "scripts" / "format-table.py"


def run(path: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), str(path), *args], capture_output=True,
                          encoding="utf-8", errors="replace", timeout=60)


class FormatTableTests(unittest.TestCase):
    def test_pipe_inside_code_span_leaves_table_unchanged(self):
        source = "# T\n\n| Key | Value |\n|---|---|\n| a | `x | y` |\n| long key | z |\n"
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "doc.md"
            path.write_text(source, encoding="utf-8")
            result = run(path)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(path.read_text(encoding="utf-8"), source)
            self.assertIn("literal pipe", result.stdout + result.stderr)

    def test_plain_table_is_aligned(self):
        with tempfile.TemporaryDirectory() as scratch:
            path = Path(scratch) / "doc.md"
            path.write_text("# T\n\n| Key | Value |\n|---|---|\n| long key | z |\n",
                            encoding="utf-8")
            self.assertEqual(run(path).returncode, 0)
            self.assertIn("| long key | z     |", path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
