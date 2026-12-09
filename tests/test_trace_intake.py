"""Tests for scripts/trace-intake.py."""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "trace-intake.py"
SPEC = importlib.util.spec_from_file_location("trace_intake", SCRIPT)
TRACE = importlib.util.module_from_spec(SPEC)
sys.modules.setdefault("trace_intake", TRACE)
SPEC.loader.exec_module(TRACE)


def run_trace(*args: str, env_extra: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    if "--host" not in args:
        args = (*args, "--host", "all")
    env = {k: v for k, v in os.environ.items()
           if not k.startswith(("CLAUDE", "CODEX_", "CURSOR_", "GEMINI_"))}
    env.pop("AI_AGENT", None)
    if env_extra:
        env.update(env_extra)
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

    def test_negated_macro_is_not_expanded(self):
        with tempfile.TemporaryDirectory() as scratch:
            project_path = make_project(Path(scratch))
            project = TRACE.Project(project_path, project_path)
            macros = {"+change": [TRACE.Ref("docs/GUIDE.md")]}
            negated = project.refs_in("Read the row without the `+change` set.", "SKILL.md", macros)
            positive = project.refs_in("Read the row with the `+change` set.", "SKILL.md", macros)
            self.assertNotIn("docs/GUIDE.md", [r.rel for r in negated])
            self.assertIn("docs/GUIDE.md", [r.rel for r in positive])

    def test_target_name_labels_single_project_model(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            data = self.model(project, "--host", "claude", "--target-name", "logical-target")
            self.assertEqual(data["target"], "logical-target")
            self.assertEqual(data["projects"][0]["name"], "logical-target")

    def test_control_plane_is_modeled(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            (project / "tools").mkdir()
            (project / "tools" / "verify.py").write_text(
                "lanes=['quick']\n# .lock killpg\n", encoding="utf-8")
            data = self.model(project, "--host", "claude")["projects"][0]
            control = data["control_plane"]
            self.assertEqual(control["verification_runner"], ["tools/verify.py"])
            self.assertEqual(control["lanes"], ["quick"])
            self.assertTrue(control["lock"])
            self.assertTrue(control["process_cleanup"])
            self.assertIn("verification-lanes", [f["kind"] for f in data["findings"]])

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
            self.assertEqual(len(self.model(project, "--host", "all")["hosts"]), 7)

    def test_devin_self_scope_detection(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            result = run_trace(str(project), "--host", "self", "--format", "json",
                               env_extra={"AI_AGENT": "devin_3000-15-14_agent"})
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(json.loads(result.stdout)["hosts"], ["devin"])

    def test_devin_rule_activation_and_recursive_skills(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            rule_dir = project / ".devin" / "rules" / "nested"
            rule_dir.mkdir(parents=True)
            (project / ".devin" / "global_rules.md").write_text("# Global\n", encoding="utf-8")
            (rule_dir / "always.md").write_text("---\ntrigger: always_on\n---\n\nAlways.\n",
                                                encoding="utf-8")
            (rule_dir / "smart.md").write_text(
                "---\ntrigger: model_decision\ndescription: Backend rules\n---\n\nLong body.\n",
                encoding="utf-8")
            (rule_dir / "glob.md").write_text(
                "---\ntrigger: glob\nglobs: '**/*.py'\n---\n\nGlob body.\n", encoding="utf-8")
            skill_dir = project / ".claude" / "skills" / "nested" / "deep"
            skill_dir.mkdir(parents=True)
            (skill_dir / "SKILL.md").write_text(
                "---\nname: deep\ndescription: Deep skill\n---\n\n# Deep\n", encoding="utf-8")
            data = self.model(project, "--host", "devin")["projects"][0]
            items = {item["file"]: item for item in data["ambient"]["devin"]}
            self.assertNotIn(".devin/global_rules.md", items)
            self.assertEqual(items[".devin/rules/nested/always.md"]["kind"], "rule")
            smart = items[".devin/rules/nested/smart.md"]
            self.assertEqual(smart["kind"], "rule-description")
            self.assertGreater(smart["tokens"], 0)
            self.assertGreater(smart["deferred_tokens"], smart["tokens"])
            self.assertEqual(items[".devin/rules/nested/glob.md"]["kind"], "conditional-rule")
            self.assertIn(".claude/skills/nested/deep/SKILL.md", items)

    def test_cursor_rules_require_mdc(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            rules = project / ".cursor" / "rules"
            rules.mkdir(parents=True)
            (rules / "plain.md").write_text("# Ignored\n", encoding="utf-8")
            (rules / "real.mdc").write_text("---\nalwaysApply: true\n---\n\nReal.\n",
                                            encoding="utf-8")
            data = self.model(project, "--host", "cursor")["projects"][0]
            files = [item["file"] for item in data["ambient"]["cursor"]]
            self.assertIn(".cursor/rules/real.mdc", files)
            self.assertNotIn(".cursor/rules/plain.md", files)

    def test_scoped_rule_with_description_stays_conditional(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            rules = project / ".github" / "instructions"
            rules.mkdir(parents=True)
            (rules / "python.instructions.md").write_text(
                "---\napplyTo: '**/*.py'\ndescription: Python rules\n---\n\nBody.\n",
                encoding="utf-8")
            data = self.model(project, "--host", "copilot")["projects"][0]
            item = next(i for i in data["ambient"]["copilot"]
                        if i["file"] == ".github/instructions/python.instructions.md")
            self.assertEqual(item["kind"], "conditional-rule")

    def test_draw_routing_includes_skill_route_rows(self):
        ops = [{"kind": "routing", "name": "plain", "max_tokens": 10},
               {"kind": "skill-route", "name": "skill", "max_tokens": 20},
               {"kind": "activation", "name": "activation", "max_tokens": 30}]
        names = [op["name"] for op in TRACE.drawn(ops, 0, {"routing"})]
        self.assertEqual(names, ["plain", "skill"])

    def test_self_scope_needs_a_detectable_agent(self):
        with tempfile.TemporaryDirectory() as scratch:
            project = make_project(Path(scratch))
            self.assertEqual(run_trace(str(project), "--host", "self").returncode, 2)

    def test_missing_surface_exits_two(self):
        with tempfile.TemporaryDirectory() as scratch:
            self.assertEqual(run_trace(scratch).returncode, 2)


if __name__ == "__main__":
    unittest.main()
