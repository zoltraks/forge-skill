"""Tests for scripts/render-templates.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "render-templates.py"
TEMPLATES = REPO_ROOT / "templates"

BASE_CONTEXT = {
    "skill-name": "sample-skill",
    "skill-title": "Sample Skill",
    "skill-purpose": "A synthetic skill for tests.",
    "skill-description": "Synthetic skill for tests.",
    "skill-version": "0.1.0",
    "skill-author": "Test Author",
    "year": "2026",
    "trigger-keywords": "- \"do the sample thing\"",
    "operations-table": "| do a sample thing | `process/sample-thing.md` |",
    "operation-catalog-table": (
        "| Operation | Family | What it covers |\n"
        "|-----------|--------|----------------|\n"
        "| do a sample thing | Execute | `process/sample-thing.md` |"
    ),
    "resource-rows": "| `assets/` | - | Sample domain assets |",
    "parameter-rows": "",
    "collection-name": "sample-collection",
    "collection-title": "Sample Collection",
    "collection-description": "Synthetic collection for tests.",
    "collection-purpose": "Route requests to member skills.",
    "member-table": "| `sample-skill` | `skills/sample-skill` | Sample purposes |",
    "gitmodules-entries": (
        '[submodule "skills/sample-skill"]\n'
        "\tpath = skills/sample-skill\n"
        "\turl = git@example.invalid:org/sample-skill.git"
    ),
}


def collect_extra_placeholders() -> set[str]:
    keys: set[str] = set()
    import re

    pattern = re.compile(r"\{\{\s*([A-Za-z][A-Za-z0-9_-]*)\s*\}\}")
    for path in TEMPLATES.glob("*.template"):
        keys.update(pattern.findall(path.read_text(encoding="utf-8")))
    return keys - set(BASE_CONTEXT)


def run_script(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


class RenderTemplatesTests(unittest.TestCase):
    def write_context(self, directory: Path, overrides: dict | None = None) -> Path:
        context = dict(BASE_CONTEXT)
        for key in collect_extra_placeholders():
            context.setdefault(key, f"SYNTHETIC {key}")
        if overrides:
            context.update(overrides)
        path = directory / "context.json"
        path.write_text(json.dumps(context), encoding="utf-8")
        return path

    def test_self_test_passes(self) -> None:
        result = run_script("--self-test")
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_render_stages_single_set(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir)
            staging = scratch_dir / "staging"
            target = scratch_dir / "sample-skill"
            result = run_script(
                "--context", str(context), "--target", str(target),
                "--staging", str(staging),
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("STAGED", result.stdout)
            self.assertTrue((staging / "SKILL.md").is_file())
            self.assertTrue((staging / "process" / "decision-modes.md").is_file())
            self.assertTrue((staging / "process" / "knowledge-transfer.md").is_file())
            self.assertFalse(target.exists(), "staging must not write the target")

    def test_render_writes_target_with_flag(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir)
            staging = scratch_dir / "staging"
            target = scratch_dir / "sample-skill"
            result = run_script(
                "--context", str(context), "--target", str(target),
                "--staging", str(staging), "--write",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((target / "SKILL.md").is_file())
            body = (target / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("name: sample-skill", body)
            self.assertNotIn("{{", body)

    def test_non_empty_target_refused_without_overwrite(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir)
            target = scratch_dir / "sample-skill"
            target.mkdir()
            (target / "existing.txt").write_text("occupied", encoding="utf-8")
            result = run_script(
                "--context", str(context), "--target", str(target), "--write",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("not empty", result.stdout)

    def test_missing_context_value_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir, {"skill-name": ""})
            target = scratch_dir / "out"
            result = run_script(
                "--context", str(context), "--target", str(target),
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("skill-name", result.stdout)

    def test_invalid_slug_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir, {"skill-name": "Bad Name!"})
            target = scratch_dir / "out"
            result = run_script(
                "--context", str(context), "--target", str(target),
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("slug", result.stdout)

    def test_unknown_set_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir)
            target = scratch_dir / "out"
            result = run_script(
                "--context", str(context), "--target", str(target),
                "--set", "nonexistent",
            )
            self.assertEqual(result.returncode, 1)
            self.assertIn("unknown template set", result.stdout)

    def test_full_table_context_does_not_duplicate_header(self) -> None:
        """A caller supplying a complete table must not produce doubled headers."""
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            full_table = (
                "| Request | Route |\n|---------|-------|\n"
                "| do a sample thing | `process/sample-thing.md` |"
            )
            context = self.write_context(
                scratch_dir, {"operations-table": full_table})
            target = scratch_dir / "sample-skill"
            result = run_script(
                "--context", str(context), "--target", str(target), "--write",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            router = (target / "SKILL.md").read_text(encoding="utf-8")
            self.assertEqual(router.count("| Request | Route |"), 1)
            self.assertEqual(router.count("|---------|-------|"), 1)
            readme = (target / "README.md").read_text(encoding="utf-8")
            self.assertNotIn("| Request | Route |", readme)
            self.assertIn("do a sample thing", readme)
            catalog = (target / "process" / "operation-catalog.md")
            self.assertTrue(catalog.is_file())
            self.assertIn("Operation | Family | What it covers",
                          catalog.read_text(encoding="utf-8"))

    def test_rendered_single_set_validates(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir)
            target = scratch_dir / "sample-skill"
            result = run_script(
                "--context", str(context), "--target", str(target), "--write",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            router = (target / "SKILL.md").read_text(encoding="utf-8")
            task_entry = router.split("## Task Entry", 1)[1].split("\n## ", 1)[0]
            for procedure in (
                "skill-activation", "operation-catalog", "skill-development",
                "session-review", "operation-timing", "json-exchange", "context-usage",
            ):
                self.assertIn(f"(process/{procedure}.md)", task_entry)
            self.assertIn("required resources as each phase begins", task_entry)
            self.assertNotIn("references/hosts/", task_entry)
            counters = (target / "process/context-usage.md").read_text(encoding="utf-8")
            timing = (target / "process/operation-timing.md").read_text(encoding="utf-8")
            profiles = target / "process"
            self.assertIn("process/agent-common.md", counters)
            for shared_procedure in (counters, timing):
                self.assertNotIn("CODEX_THREAD_ID", shared_procedure)
                self.assertNotIn("CLAUDE_CODE_", shared_procedure)
            indexes = (profiles / "agent-common.md").read_text(encoding="utf-8")
            self.assertIn("unknown, ambiguous, contradictory, unsupported", indexes)
            codex = (profiles / "agent-codex.md").read_text(encoding="utf-8")
            claude = (profiles / "agent-claude.md").read_text(encoding="utf-8")
            self.assertIn("Never use `CODEX_THREAD_ID` to locate evidence", codex)
            self.assertIn("Never discover, read, or mine `.claude/projects` transcripts", claude)
            validator = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "validate-skill.py"),
                 str(target)],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            # Agent-written files (process/README.md etc.) are absent in a pure
            # render, so structural failures are acceptable - placeholder and
            # frontmatter failures are not.
            for line in validator.stdout.splitlines():
                self.assertNotIn("unresolved template placeholder", line)
                self.assertNotIn("frontmatter", line)

    def test_knowledge_transfer_template_propagates(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir)
            target = scratch_dir / "sample-skill"
            result = run_script(
                "--context", str(context), "--target", str(target), "--write",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            procedure = (target / "process" / "knowledge-transfer.md").read_text(
                encoding="utf-8")
            for heading in (
                "Purpose", "When This Applies", "Inputs",
                "Source Capture And Trust Boundary", "Extraction",
                "Verification And Reconciliation", "Adoption Plan", "Approval",
                "Apply", "Validate", "Report", "What Does Not Apply",
            ):
                self.assertIn(f"## {heading}", procedure)
            router = (target / "SKILL.md").read_text(encoding="utf-8")
            self.assertIn("process/knowledge-transfer.md", router)
            catalog = (target / "process" / "operation-catalog.md").read_text(
                encoding="utf-8")
            self.assertIn("knowledge transfer", catalog)
            evals = (target / "evals" / "evals.json").read_text(encoding="utf-8")
            self.assertIn("process/knowledge-transfer.md", evals)

    def test_collection_set_renders(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir)
            target = scratch_dir / "sample-collection"
            result = run_script(
                "--context", str(context), "--target", str(target),
                "--set", "collection", "--write",
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertTrue((target / "SKILL.md").is_file())
            self.assertTrue((target / "process" / "member-contract.md").is_file())
            self.assertTrue((target / ".gitmodules").is_file())
            for relative_path in (
                "process/context-usage.md", "process/operation-timing.md",
                "process/json-exchange.md", "process/agent-common.md",
                "process/agent-codex.md", "process/agent-claude.md",
                "process/agent-portable.md", "process/agent-devin.md",
            ):
                self.assertTrue((target / relative_path).is_file(), relative_path)
            counters = (target / "process/context-usage.md").read_text(encoding="utf-8")
            self.assertIn("process/agent-common.md", counters)
            self.assertNotIn("CODEX_THREAD_ID", counters)


if __name__ == "__main__":
    unittest.main()
