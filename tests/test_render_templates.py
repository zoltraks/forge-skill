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

    def test_run_evals_template_matches_repository_script(self) -> None:
        template = (TEMPLATES / "skill-run-evals.template").read_bytes()
        script = (REPO_ROOT / "scripts" / "run-evals.py").read_bytes()
        self.assertEqual(template, script)

    def test_run_evals_script_embeds_no_workspace_paths(self) -> None:
        for path in (TEMPLATES / "skill-run-evals.template",
                     REPO_ROOT / "scripts" / "run-evals.py"):
            source = path.read_text(encoding="utf-8")
            for literal in ("work/", "skill-local", '"work"', "'work'"):
                self.assertNotIn(literal, source, f"{path.name} embeds {literal}")
            self.assertIn("--output", source)
            self.assertIn("required", source)

    def test_platform_notes_template_matches_repository_copy(self) -> None:
        template = (TEMPLATES / "platform-install-notes.template").read_text(encoding="utf-8")
        expected = template.replace("{{skill-name}}", "forge-skill")
        actual = (REPO_ROOT / "platform" / "README.md").read_text(encoding="utf-8")
        self.assertEqual(expected, actual)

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
            self.assertTrue((staging / "platform" / "README.md").is_file())
            self.assertTrue((staging / "scripts" / "run-evals.py").is_file())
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
            # A pure render intentionally leaves the agent-written indexes and
            # domain procedures to phase 3, so add the minimal evidenced files
            # the synthetic architecture names before running the astra gate.
            (target / "process" / "README.md").write_text(
                "# Process\n\n| File | Role |\n|------|------|\n| `sample-thing.md` | Sample procedure |\n",
                encoding="utf-8")
            (target / "process" / "sample-thing.md").write_text(
                "# Sample Thing\n\n## Purpose\n\nSynthetic procedure for renderer validation.\n",
                encoding="utf-8")
            (target / "scripts" / "README.md").write_text(
                "# Scripts\n\n| Tool | Role |\n|------|------|\n| `run-evals.py` | Manual evaluation scaffold |\n",
                encoding="utf-8")
            validator = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "validate-skill.py"),
                 str(target)],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(validator.returncode, 0, validator.stdout + validator.stderr)
            eval_listing = subprocess.run(
                [sys.executable, str(target / "scripts" / "run-evals.py"), "--list"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(eval_listing.returncode, 0, eval_listing.stdout + eval_listing.stderr)
            self.assertIn("CASES", eval_listing.stdout)
            self.assertIn("ARMS with_skill, without_skill", eval_listing.stdout)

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

    def render_spec_skill(self, scratch_dir: Path) -> Path:
        context = self.write_context(scratch_dir)
        target = scratch_dir / "sample-skill"
        result = run_script(
            "--context", str(context), "--target", str(target),
            "--set", "spec", "--write",
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return target

    def test_rendered_spec_set_validates_with_platform_and_eval_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            target = self.render_spec_skill(Path(scratch))
            self.assertTrue((target / "platform" / "README.md").is_file())
            self.assertTrue((target / "scripts" / "run-evals.py").is_file())
            self.assertIn("/work", (target / ".gitignore").read_text(encoding="utf-8"))
            notes = (target / "platform" / "README.md").read_text(encoding="utf-8")
            self.assertIn(".agents/skills/sample-skill/SKILL.md", notes)
            self.assertIn("one level deep", notes)
            self.assertNotIn("always_on", notes)
            self.assertFalse(list(target.rglob("*.mdc")))
            self.assertFalse(list(target.rglob("kilo.jsonc")))
            validator = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "validate-skill.py"),
                 str(target), "--profile", "spec"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(validator.returncode, 0, validator.stdout + validator.stderr)

    def test_generated_run_evals_scaffolds_manual_harness(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            target = self.render_spec_skill(Path(scratch))
            runner = target / "scripts" / "run-evals.py"
            source = runner.read_text(encoding="utf-8")
            for forbidden in ("import requests", "import urllib", "import socket", "import subprocess"):
                self.assertNotIn(forbidden, source)
            listing = subprocess.run(
                [sys.executable, str(runner), "--list"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(listing.returncode, 0, listing.stdout + listing.stderr)
            self.assertIn("CASES 2", listing.stdout)
            self.assertIn("case 1:", listing.stdout)
            self.assertIn("ARMS with_skill, without_skill", listing.stdout)
            self.assertFalse((target / "work").exists())

            scaffold = subprocess.run(
                [sys.executable, str(runner), "--iteration", "3", "--output", "work/evals/iteration-3"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(scaffold.returncode, 0, scaffold.stdout + scaffold.stderr)
            iteration = target / "work" / "evals" / "iteration-3"
            checklist = iteration / "eval-1" / "with_skill" / "grading-checklist.md"
            self.assertTrue(checklist.is_file())
            self.assertTrue((iteration / "eval-1" / "without_skill" / "grading-checklist.md").is_file())
            self.assertTrue((iteration / "eval-1" / "prompt.md").is_file())
            checklist_text = checklist.read_text(encoding="utf-8")
            self.assertIn("Verdict: PASS or FAIL", checklist_text)
            self.assertIn("Quoted evidence", checklist_text)
            grading_path = iteration / "eval-1" / "with_skill" / "grading.json"
            grading = json.loads(grading_path.read_text(encoding="utf-8"))
            self.assertEqual(grading["schema"], "manual-eval-grading/1")
            self.assertEqual(len(grading["assertions"]), 1)
            self.assertIsNone(grading["assertions"][0]["verdict"])
            readme = (iteration / "README.md").read_text(encoding="utf-8")
            self.assertIn("No script in this scaffold calls a model API", readme)
            tracking = json.loads((iteration / "arm-tracking.json").read_text(encoding="utf-8"))
            self.assertEqual(tracking["schema"], "manual-eval-arms/1")
            self.assertEqual(tracking["cases"]["1"]["arms"]["with_skill"]["status"], "pending")
            self.assertEqual(tracking["cases"]["1"]["arms"]["without_skill"]["status"], "pending")

    def test_generated_run_evals_preserves_records_and_contains_output(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            target = self.render_spec_skill(scratch_dir)
            runner = target / "scripts" / "run-evals.py"
            missing = subprocess.run(
                [sys.executable, str(runner), "--iteration", "1"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(missing.returncode, 1)
            self.assertIn("--output is required", missing.stdout)
            first = subprocess.run(
                [sys.executable, str(runner), "--iteration", "1", "--output", "work/evals/iteration-1"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(first.returncode, 0, first.stdout + first.stderr)
            checklist = target / "work" / "evals" / "iteration-1" / "eval-1" / "with_skill" / "grading-checklist.md"
            checklist.write_text("CUSTOM RECORD\n", encoding="utf-8")
            second = subprocess.run(
                [sys.executable, str(runner), "--iteration", "1", "--output", "work/evals/iteration-1"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(second.returncode, 0, second.stdout + second.stderr)
            self.assertIn("existing kept", second.stdout)
            self.assertEqual(checklist.read_text(encoding="utf-8"), "CUSTOM RECORD\n")

            marked = subprocess.run(
                [sys.executable, str(runner), "--iteration", "1", "--output", "work/evals/iteration-1", "--mark",
                 "1", "with_skill", "complete", "--note", "smoke run"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(marked.returncode, 0, marked.stdout + marked.stderr)
            tracking_path = target / "work" / "evals" / "iteration-1" / "arm-tracking.json"
            tracking = json.loads(tracking_path.read_text(encoding="utf-8"))
            record = tracking["cases"]["1"]["arms"]["with_skill"]
            self.assertEqual(record["status"], "complete")
            self.assertEqual(record["notes"], "smoke run")

            third = subprocess.run(
                [sys.executable, str(runner), "--iteration", "1", "--output", "work/evals/iteration-1"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(third.returncode, 0, third.stdout + third.stderr)
            tracking = json.loads(tracking_path.read_text(encoding="utf-8"))
            self.assertEqual(tracking["cases"]["1"]["arms"]["with_skill"]["status"], "complete")

            relative = subprocess.run(
                [sys.executable, str(runner), "--output", "work/evals/custom"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(relative.returncode, 0, relative.stdout + relative.stderr)
            self.assertTrue((target / "work" / "evals" / "custom" / "arm-tracking.json").is_file())

            outside = scratch_dir / "outside"
            escaped = subprocess.run(
                [sys.executable, str(runner), "--output", str(outside)],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(escaped.returncode, 1)
            self.assertIn("inside the skill directory", escaped.stdout)
            self.assertFalse(outside.exists())

    def test_plugin_payload_carries_spec_platform_and_eval_artifacts(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            scratch_dir = Path(scratch)
            context = self.write_context(scratch_dir, {
                "plugin-name": "sample-plugin",
                "plugin-version": "0.1.0",
                "plugin-description": "Synthetic plugin package for tests.",
                "plugin-author": "Test Author",
            })
            plugin_root = scratch_dir / "sample-plugin"
            plugin = run_script(
                "--context", str(context), "--target", str(plugin_root),
                "--set", "plugin", "--write",
            )
            self.assertEqual(plugin.returncode, 0, plugin.stdout + plugin.stderr)
            manifest_path = plugin_root / ".claude-plugin" / "plugin.json"
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            self.assertEqual(manifest["name"], "sample-plugin")
            self.assertEqual(manifest["version"], "0.1.0")
            self.assertEqual(manifest["author"]["name"], "Test Author")
            payload = plugin_root / "skills" / "sample-skill"
            spec = run_script(
                "--context", str(context), "--target", str(payload),
                "--set", "spec", "--write",
            )
            self.assertEqual(spec.returncode, 0, spec.stdout + spec.stderr)
            self.assertTrue((payload / "platform" / "README.md").is_file())
            self.assertTrue((payload / "scripts" / "run-evals.py").is_file())
            self.assertTrue((payload / ".gitignore").is_file())
            validator = subprocess.run(
                [sys.executable, str(REPO_ROOT / "scripts" / "validate-skill.py"),
                 str(payload), "--profile", "spec"],
                capture_output=True, encoding="utf-8", errors="replace", timeout=60,
            )
            self.assertEqual(validator.returncode, 0, validator.stdout + validator.stderr)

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
