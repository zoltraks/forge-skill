"""Tests for scripts/trace-intake.py."""

from __future__ import annotations

import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "trace-intake.py"


def run_trace(*args: str) -> subprocess.CompletedProcess:
    if "--host" not in args:
        args = (*args, "--host", "all")
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE", "CODEX_", "CURSOR_", "GEMINI_"))}
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True,
                          encoding="utf-8", errors="replace", timeout=60, env=env)


def make_project(root: Path) -> Path:
    project = root / "sample-app"
    (project / "docs").mkdir(parents=True)
    (project / "CLAUDE.md").write_text("@AGENTS.md\n\n# Adapter\n", encoding="utf-8")
    (project / "AGENTS.md").write_text(
        "# Sample\n\nRows marked `+change` also read `docs/GUIDE.md`.\n\n"
        "| Task | Read | Verify |\n|------|------|--------|\n"
        "| Backend change | `+change` `GUIDE#Backend` | `docs/CHECKS.md` |\n"
        "| Question | `docs/FAQ.md` | none |\n", encoding="utf-8")
    (project / "docs" / "GUIDE.md").write_text(
        "# Guide\n\n## Backend\n\nSee `docs/DEEP.md`.\n\n## Frontend\n\n" + "x " * 4000,
        encoding="utf-8")
    (project / "docs" / "FAQ.md").write_text("# FAQ\n\nShort.\n", encoding="utf-8")
    (project / "docs" / "DEEP.md").write_text("# Deep\n\n" + "y " * 400, encoding="utf-8")
    (project / "docs" / "CHECKS.md").write_text("# Checks\n", encoding="utf-8")
    (project / "docs" / "ORPHAN.md").write_text("# Orphan\n", encoding="utf-8")
    return project


class TraceIntakeTests(unittest.TestCase):
    def model(self, target: Path, *extra: str) -> dict:
        result = run_trace(str(target), "--format", "json", *extra)
        self.assertEqual(result.returncode, 0, result.stderr)
        return json.loads(result.stdout)

    def test_claude_import_is_ambient(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            data = self.model(project, "--host", "claude")["projects"][0]
            files = [item["file"] for item in data["ambient"]["claude"]]
            self.assertEqual(files, ["CLAUDE.md", "AGENTS.md"])

    def test_macro_and_section_reads(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            data = self.model(project, "--host", "claude")["projects"][0]
            op = next(o for o in data["operations"] if o["name"] == "Backend change")
            required = [r["ref"] for r in op["path"]["required"]]
            self.assertIn("docs/GUIDE.md", required)
            self.assertEqual(sum(1 for r in required if r.startswith("docs/GUIDE.md")), 1)
            self.assertNotIn("docs/CHECKS.md", required)
            possible = [p["ref"] for p in op["path"]["possible"]]
            self.assertIn("docs/DEEP.md", possible)
            self.assertGreaterEqual(op["max_tokens"], op["min_tokens"])

    def test_cold_docs_reported(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            data = self.model(project)["projects"][0]
            self.assertIn("docs/ORPHAN.md", data["unreached_docs"])

    def test_folder_of_projects(self):
        with tempfile.TemporaryDirectory() as scratch:
            make_project(Path(scratch))
            other = Path(scratch) / "other-skill"
            other.mkdir()
            (other / "SKILL.md").write_text(
                "---\nname: other-skill\ndescription: Sample.\n---\n\n# Other\n", encoding="utf-8")
            data = self.model(Path(scratch))
            self.assertEqual(sorted(p["name"] for p in data["projects"]),
                             ["other-skill", "sample-app"])

    def test_html_and_markdown_render(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            sections = {"arc42": ("Context and Scope", "Runtime View", "Glossary"),
                        "intake": ("Summary", "Session Start", "Operations", "Findings")}
            for style, names in sections.items():
                for fmt, marker in (("md", "```mermaid"), ("html", '<svg class="dg"')):
                    out = Path(scratch) / f"report-{style}.{fmt}"
                    result = run_trace(str(project), "--format", fmt, "--style", style,
                                       "--out", str(out))
                    self.assertEqual(result.returncode, 0, result.stderr)
                    text = out.read_text(encoding="utf-8")
                    self.assertIn(marker, text)
                    self.assertIn("block-beta" if fmt == "md" else 'rx="6"', text)
                    self.assertIn("About This Report", text)
                    self.assertNotIn("cdn.jsdelivr", text)
                    self.assertNotIn("{{report-", text)
                    self.assertNotIn("{{mermaid-", text)
                    for section in names:
                        self.assertIn(section, text)

    def test_host_scopes(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            self.assertEqual(self.model(project, "--host", "minimal")["hosts"], ["claude", "codex"])
            self.assertEqual(len(self.model(project, "--host", "all")["hosts"]), 6)

    def test_self_scope_needs_a_detectable_agent(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            self.assertEqual(run_trace(str(project), "--host", "self").returncode, 2)

    def test_missing_surface_exits_two(self):
        with tempfile.TemporaryDirectory() as scratch:
            self.assertEqual(run_trace(scratch).returncode, 2)


if __name__ == "__main__":
    unittest.main()
