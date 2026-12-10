"""Tests for scripts/validate-skill.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "validate-skill.py"


def run_validator(target: Path, *extra: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), str(target), *extra],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )


def make_skill(root: Path, name: str = "sample-skill", **overrides: str) -> Path:
    skill = root / name
    skill.mkdir(parents=True)
    frontmatter = overrides.get(
        "frontmatter",
        f'---\nname: {name}\ndescription: >-\n  A sample skill.\nlicense: MIT\n'
        f'metadata:\n  version: "0.1.0"\n---\n\n# Sample\n',
    )
    (skill / "SKILL.md").write_text(frontmatter, encoding="utf-8")
    for filename in ("AGENTS.md", "README.md", "LICENSE.md"):
        (skill / filename).write_text(f"# {filename}\n", encoding="utf-8")
    for directory in ("process", "scripts", "docs", "evals"):
        (skill / directory).mkdir()
    for proc in ("skill-activation", "json-exchange", "operation-timing", "context-usage",
                 "operation-catalog", "session-review", "knowledge-transfer",
                 "decision-modes", "parallel-execution", "skill-housekeeping",
                 "self-healing", "skill-development", "skill-update"):
        content = "# Procedure\n\nautonomous fully autonomous verbose\n"
        (skill / "process" / f"{proc}.md").write_text(content, encoding="utf-8")
    strict_context = (
        "# Context Usage\n\n"
        "Only two evidence classes qualify for user-facing context-in-use reporting.\n"
        "Authoritative user-visible current-context occupancy output for the active session qualifies.\n"
        "Verbatim host output explicitly supplied in the active conversation qualifies.\n"
        "Values visible only to the model are not user-visible.\n"
        "Internal values are never used for operational control.\n"
        "Snapshots sit immediately before and immediately after the operation.\n"
        "Treat compaction as discontinuity.\n"
        "Absent evidence says Context usage is unavailable on this host once per session.\n"
    )
    (skill / "process" / "context-usage.md").write_text(strict_context, encoding="utf-8")
    profile_text = {
        "agent-common": "Profiles never expand the qualifying evidence classes. Hidden values are never used for operational control. Uncertainty resolves as unavailable.\n",
        "agent-devin": "Context usage is unavailable on Devin unless the active request explicitly supplies qualifying verbatim user-visible output. Never use values visible only to the model.\n",
        "agent-codex": "Only explicitly supplied verbatim user-visible Codex output values qualify. Never discover, select, read, or mine rollout files. Never use token_count or last_token_usage.\n",
        "agent-claude": "Only explicitly supplied verbatim user-visible Claude Code output values qualify. Never discover, read, or mine .claude/projects transcripts. Never sum or convert usage object fields.\n",
        "agent-portable": "Use only the two qualifying evidence classes. No estimate basis qualifies.\n",
    }
    for stem, text in profile_text.items():
        (skill / "process" / f"{stem}.md").write_text("# Profile\n\n" + text, encoding="utf-8")
    for doc in ("STYLE", "VERSIONING", "MAINTENANCE", "CONTRIBUTING", "SECURITY",
                "README"):
        (skill / "docs" / f"{doc}.md").write_text(f"# {doc}\n", encoding="utf-8")
    (skill / "scripts" / "check-update.py").write_text("# checker\n",
                                                     encoding="utf-8")
    (skill / "scripts" / "check-all.py").write_text("# suite\n",
                                                    encoding="utf-8")
    (skill / "scripts" / "check-all.json").write_text(
        json.dumps({"version": 1, "steps": []}), encoding="utf-8")
    evals = {"skill_name": name, "evals": [
        {"id": 1, "prompt": "p", "expected_output": "e", "files": [],
         "expectations": ["x"]},
    ]}
    (skill / "evals" / "evals.json").write_text(json.dumps(evals),
                                              encoding="utf-8")
    return skill


class ValidateSkillTests(unittest.TestCase):
    def test_forge_itself_passes(self) -> None:
        result = run_validator(REPO_ROOT)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS", result.stdout)

    def test_recognized_canonical_names_are_scoped(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            references = skill / "references"
            references.mkdir()
            (references / "PREPARATION.md").write_text("# Canonical asset\n")
            self.assertEqual(run_validator(skill).returncode, 0)
            (references / "OTHER.md").write_text("# Other asset\n")
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("references/OTHER.md is not lowercase kebab-case", result.stdout)
            self.assertNotIn("references/PREPARATION.md is not lowercase kebab-case", result.stdout)

    def test_bare_list_evals_validate_by_structure(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            evals = skill / "evals" / "evals.json"
            case = {"id": "example", "query": "Design a site.", "should_trigger": True,
                    "expectations": ["Select the design route."]}
            evals.write_text(json.dumps([case]))
            self.assertEqual(run_validator(skill).returncode, 0)
            case["should_trigger"] = "true"
            evals.write_text(json.dumps([case, case]))
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("no boolean should_trigger", result.stdout)
            self.assertIn("duplicate string id", result.stdout)

    def test_missing_directory_fails(self) -> None:
        result = run_validator(Path("/nonexistent-skill-dir"))
        self.assertEqual(result.returncode, 1)

    def test_missing_skill_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "empty-skill"
            root.mkdir()
            result = run_validator(root)
            self.assertEqual(result.returncode, 1)
            self.assertIn("SKILL.md is missing", result.stdout)

    def test_name_directory_mismatch_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = Path(scratch) / "wrong-name"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: right-name\ndescription: x\n---\n# t\n",
                encoding="utf-8",
            )
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("does not match directory", result.stdout)

    def test_missing_shared_procedure_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "json-exchange.md").unlink()
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("json-exchange", result.stdout)

    def test_missing_knowledge_transfer_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "knowledge-transfer.md").unlink()
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("knowledge-transfer", result.stdout)

    def test_missing_governance_doc_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "docs" / "SECURITY.md").unlink()
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("SECURITY.md", result.stdout)

    def test_valid_synthetic_skill_passes(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            result = run_validator(skill)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_leftover_placeholder_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "README.md").write_text("# {{skill-name}}\n",
                                           encoding="utf-8")
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("placeholder", result.stdout)

    def test_invalid_evals_json_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "evals" / "evals.json").write_text("{not json",
                                                      encoding="utf-8")
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("JSON", result.stdout)

    def test_decision_modes_coverage(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "decision-modes.md").write_text(
                "# Modes\n\ninteractive only\n", encoding="utf-8",
            )
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("fully autonomous", result.stdout)

    def test_obsolete_context_authorization_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            context = skill / "process" / "context-usage.md"
            context.write_text(context.read_text(encoding="utf-8") +
                               "\nA measured or explicitly marked estimate counts as usable.\n",
                               encoding="utf-8")
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("authorizes obsolete context evidence", result.stdout)

    def test_internal_evidence_instruction_fails_but_prohibition_passes(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            result = run_validator(skill)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            codex = skill / "process" / "agent-codex.md"
            codex.write_text(codex.read_text(encoding="utf-8") +
                             "\nUse token_count from the rollout as current occupancy.\n",
                             encoding="utf-8")
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("instructs use of internal context evidence", result.stdout)

    def test_workspace_reference_is_advisory_not_fail(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "SKILL.md").write_text(
                "---\nname: sample-skill\ndescription: >-\n  A sample skill.\n"
                'license: MIT\nmetadata:\n  version: "0.1.0"\n---\n\n'
                "# Sample\n\nWrite the report to work/report.md.\n",
                encoding="utf-8",
            )
            result = run_validator(skill)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("ADVISORY root reference targets the workspace",
                          result.stdout)

    def test_external_root_reference_is_advisory_not_fail(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "SKILL.md").write_text(
                "---\nname: sample-skill\ndescription: >-\n  A sample skill.\n"
                'license: MIT\nmetadata:\n  version: "0.1.0"\n---\n\n'
                "# Sample\n\nThe memory repository reads settings/lucy/tools.json.\n",
                encoding="utf-8",
            )
            result = run_validator(skill)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("ADVISORY root reference resolves in no known root",
                          result.stdout)

    def test_broken_reference_into_existing_tree_still_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "SKILL.md").write_text(
                "---\nname: sample-skill\ndescription: >-\n  A sample skill.\n"
                'license: MIT\nmetadata:\n  version: "0.1.0"\n---\n\n'
                "# Sample\n\nSee references/missing-doc.md for details.\n",
                encoding="utf-8",
            )
            result = run_validator(skill)
            self.assertEqual(result.returncode, 1)
            self.assertIn("root reference does not resolve", result.stdout)


def make_spec_skill(root: Path, name: str = "spec-skill") -> Path:
    skill = root / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        f'---\nname: {name}\ndescription: >-\n  A minimal spec skill.\n'
        'license: MIT\n---\n\n# Spec Sample\n',
        encoding="utf-8",
    )
    return skill


class SpecProfileTests(unittest.TestCase):
    def test_minimal_spec_skill_passes_spec_profile(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_spec_skill(Path(scratch))
            result = run_validator(skill, "--profile", "spec")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("spec", result.stdout)

    def test_minimal_spec_skill_fails_astra_profile(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_spec_skill(Path(scratch))
            result = run_validator(skill, "--profile", "astra")
            self.assertEqual(result.returncode, 1)
            self.assertIn("required file missing", result.stdout)

    def test_spec_profile_rejects_bad_name(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = Path(scratch) / "bad--name"
            skill.mkdir()
            (skill / "SKILL.md").write_text(
                "---\nname: bad--name\ndescription: x\n---\n# t\n",
                encoding="utf-8",
            )
            result = run_validator(skill, "--profile", "spec")
            self.assertEqual(result.returncode, 1)
            self.assertIn("hyphens", result.stdout)

    def test_spec_profile_missing_skill_file_fails(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "empty-skill"
            root.mkdir()
            result = run_validator(root, "--profile", "spec")
            self.assertEqual(result.returncode, 1)
            self.assertIn("SKILL.md is missing", result.stdout)

    def test_spec_evals_use_assertions_schema(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_spec_skill(Path(scratch))
            (skill / "evals").mkdir()
            evals = {"skill_name": "spec-skill", "evals": [
                {"id": 1, "prompt": "p", "expected_output": "e",
                 "files": [], "assertions": ["x"]},
            ]}
            (skill / "evals" / "evals.json").write_text(json.dumps(evals),
                                                      encoding="utf-8")
            result = run_validator(skill, "--profile", "spec")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_spec_evals_reject_expectations_schema(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_spec_skill(Path(scratch))
            (skill / "evals").mkdir()
            evals = {"skill_name": "spec-skill", "evals": [
                {"id": 1, "prompt": "p", "expected_output": "e",
                 "files": [], "expectations": ["x"]},
            ]}
            (skill / "evals" / "evals.json").write_text(json.dumps(evals),
                                                      encoding="utf-8")
            result = run_validator(skill, "--profile", "spec")
            self.assertEqual(result.returncode, 1)
            self.assertIn("assertions", result.stdout)

    def test_eval_issue_names_id_when_it_differs_from_position(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_spec_skill(Path(scratch))
            (skill / "evals").mkdir()
            evals = {"skill_name": "spec-skill", "evals": [
                {"id": 1, "prompt": "p", "expected_output": "e",
                 "files": [], "assertions": ["x"]},
                {"id": 7, "prompt": "p", "files": [], "assertions": ["x"]},
            ]}
            (skill / "evals" / "evals.json").write_text(json.dumps(evals),
                                                      encoding="utf-8")
            result = run_validator(skill, "--profile", "spec")
            self.assertEqual(result.returncode, 1)
            self.assertIn("FAIL eval 2 (id 7) has no expected_output", result.stdout)

    def test_spec_profile_on_astra_layout_prints_mismatch_advisory(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_spec_skill(Path(scratch))
            (skill / "AGENTS.md").write_text("# Agent Instructions\n", encoding="utf-8")
            (skill / "scripts").mkdir()
            (skill / "scripts" / "check-update.py").write_text("", encoding="utf-8")
            (skill / "process").mkdir()
            (skill / "process" / "skill-activation.md").write_text("# Activation\n",
                                                                   encoding="utf-8")
            result = run_validator(skill, "--profile", "spec")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            last_line = result.stdout.strip().splitlines()[-1]
            self.assertTrue(last_line.startswith("ADVISORY the tree carries the astra"),
                            result.stdout)

    def test_spec_profile_on_spec_layout_prints_no_mismatch_advisory(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_spec_skill(Path(scratch))
            result = run_validator(skill, "--profile", "spec")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("astra member layout", result.stdout)


if __name__ == "__main__":
    unittest.main()
