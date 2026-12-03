"""Tests for scripts/optimize-docs.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "optimize-docs.py"

PROCEDURE = """# Sample Procedure

## Purpose

> **Scope:** A sample procedure for the optimizer tests.

In order to be able to run the check, you must always run `sample-check.py --strict` before the apply step.

Never apply a change unless the check passed.

| Step  | Tool              |
|-------|-------------------|
| check | `sample-check.py` |
| apply | `sample-apply.py` |

```bash
python3 scripts/sample-check.py --strict
```

See [the index](README.md) for 3 more tools.
"""

OPTIMIZED = PROCEDURE.replace(
    "In order to be able to run the check, you must always run",
    "You must always run")

TRACE = {"status": "optimized", "summary": "Removed a wordy lead-in.",
         "changes": [{"original": "In order to be able to run the check, "
                                  "you must always run",
                      "candidate": "You must always run",
                      "reason": "The lead-in restated the purpose."}]}


def run_tool(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, encoding="utf-8", errors="replace", timeout=120)


def write_bytes(path: Path, text: str, crlf: bool = False) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    data = text.replace("\n", "\r\n") if crlf else text
    path.write_bytes(data.encode("utf-8"))


def build_skill(root: Path, crlf: bool = False) -> Path:
    skill = root / "sample-skill"
    write_bytes(skill / "SKILL.md", "---\nname: sample-skill\n---\n\n"
                "# Sample\n\nRoute to `process/sample-procedure.md`.\n", crlf)
    write_bytes(skill / "README.md", "# Sample\n\nHuman overview.\n", crlf)
    write_bytes(skill / "CHANGELOG.md", "# Changelog\n\n- 0.1.0\n", crlf)
    write_bytes(skill / "process" / "README.md",
                "# Process\n\n- `sample-procedure.md`\n", crlf)
    write_bytes(skill / "process" / "sample-procedure.md", PROCEDURE, crlf)
    write_bytes(skill / "tests" / "fixtures" / "case.md", "# Fixture\n", crlf)
    write_bytes(skill / "docs" / "decisions" / "0001-choice.md",
                "# Choice\n", crlf)
    write_bytes(skill / "translations" / "en-pl" / "terms.md",
                "# Terms\n", crlf)
    write_bytes(skill / "references" / "template" / "report.md",
                "# Report\n", crlf)
    return skill


class OptimizeDocsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.stage = self.root / "stage"

    def tearDown(self) -> None:
        self.tmp.cleanup()

    def plan(self, skill: Path, *extra: str) -> None:
        result = run_tool("plan", str(skill), "--stage", str(self.stage),
                          *extra)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def candidate(self, rel: str, text: str, trace: dict | None) -> None:
        write_bytes(self.stage / "candidate" / rel, text)
        if trace is not None:
            path = self.stage / "trace" / f"{rel}.json"
            path.write_text(json.dumps(trace), encoding="utf-8")

    def mark_rest(self, skip: str) -> None:
        manifest = json.loads((self.stage / "manifest.json").read_text(
            encoding="utf-8"))
        for doc in manifest["documents"]:
            if doc["status"] == "candidate" and doc["path"] != skip:
                result = run_tool("mark", str(self.stage), doc["path"],
                                  "--status", "unchanged",
                                  "--reason", "Already concise.")
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_usage_errors(self) -> None:
        self.assertEqual(run_tool().returncode, 2)
        self.assertEqual(run_tool("scan", str(self.root / "missing"))
                         .returncode, 2)
        self.assertEqual(run_tool("check", str(self.root)).returncode, 2)

    def test_scan_classifies_and_protects(self) -> None:
        skill = build_skill(self.root)
        result = run_tool("scan", str(skill), "--json")
        self.assertEqual(result.returncode, 0, result.stderr)
        docs = {doc["path"]: doc for doc in
                json.loads(result.stdout)["documents"]}
        self.assertEqual(docs["SKILL.md"]["classification"], "skill-router")
        self.assertEqual(docs["process/sample-procedure.md"]["status"],
                         "candidate")
        self.assertEqual(docs["process/README.md"]["classification"],
                         "resource-index")
        for rel in ("README.md", "CHANGELOG.md", "tests/fixtures/case.md",
                    "docs/decisions/0001-choice.md",
                    "translations/en-pl/terms.md",
                    "references/template/report.md"):
            self.assertEqual(docs[rel]["status"], "protected", rel)
        self.assertIsNone(docs["SKILL.md"]["metrics"]["tokens"])

    def test_nested_repository_is_excluded(self) -> None:
        skill = build_skill(self.root)
        write_bytes(skill / "skills" / "member" / "SKILL.md", "# Member\n")
        (skill / "skills" / "member" / ".git").write_text("gitdir: x\n")
        result = run_tool("scan", str(skill), "--json")
        data = json.loads(result.stdout)
        self.assertNotIn("skills/member/SKILL.md",
                         {doc["path"] for doc in data["documents"]})
        self.assertIn({"path": "skills/member",
                       "reason": "nested-repository"}, data["excluded_dirs"])

    def test_full_cycle_restores_crlf_and_applies(self) -> None:
        skill = build_skill(self.root, crlf=True)
        self.plan(skill)
        rel = "process/sample-procedure.md"
        self.candidate(rel, OPTIMIZED, TRACE)
        self.mark_rest(rel)
        check = run_tool("check", str(self.stage))
        self.assertEqual(check.returncode, 0, check.stdout)
        dry = run_tool("apply", str(self.stage))
        self.assertIn("would-write", dry.stdout)
        self.assertIn("In order to", (skill / rel).read_text("utf-8"))
        wrote = run_tool("apply", str(self.stage), "--write")
        self.assertEqual(wrote.returncode, 0, wrote.stdout)
        data = (skill / rel).read_bytes()
        self.assertNotIn(b"In order to", data)
        self.assertEqual(data.count(b"\n"), data.count(b"\r\n"))
        verify = run_tool("verify", str(self.stage))
        self.assertEqual(verify.returncode, 0, verify.stdout)
        report = (self.stage / "report.md").read_text("utf-8")
        for heading in ("## Executive Summary", "## Per-Document Results",
                        "## Final Assessment"):
            self.assertIn(heading, report)
        self.assertIn("not measured", report)
        restore = run_tool("restore", str(self.stage), "--write")
        self.assertEqual(restore.returncode, 0, restore.stdout)
        self.assertIn(b"In order to", (skill / rel).read_bytes())

    def test_pending_documents_fail_check(self) -> None:
        skill = build_skill(self.root)
        self.plan(skill)
        check = run_tool("check", str(self.stage))
        self.assertEqual(check.returncode, 1)
        self.assertIn("pending", check.stdout)

    def assert_rejected(self, text: str, reason: str,
                        trace: dict | None = TRACE) -> None:
        skill = build_skill(self.root)
        self.plan(skill)
        rel = "process/sample-procedure.md"
        self.candidate(rel, text, trace)
        self.mark_rest(rel)
        check = run_tool("check", str(self.stage))
        self.assertEqual(check.returncode, 1, check.stdout)
        self.assertIn(reason, check.stdout)
        apply = run_tool("apply", str(self.stage), "--write")
        self.assertIn("not-applied", apply.stdout)
        self.assertIn("In order to", (skill / rel).read_text("utf-8"))

    def test_lost_code_span_is_rejected(self) -> None:
        self.assert_rejected(OPTIMIZED.replace(
            "run `sample-check.py --strict` before", "run the check before"),
            "code-span-lost")

    def test_lost_heading_is_rejected(self) -> None:
        self.assert_rejected(OPTIMIZED.replace("## Purpose\n\n", ""),
                             "heading-lost")

    def test_changed_fence_is_rejected(self) -> None:
        self.assert_rejected(OPTIMIZED.replace(" --strict", ""),
                             "fence-changed")

    def test_broken_table_alignment_is_rejected(self) -> None:
        self.assert_rejected(OPTIMIZED.replace(
            "| check | `sample-check.py` |", "| check | `sample-check.py`|"),
            "table")

    def test_hard_wrap_is_rejected(self) -> None:
        self.assert_rejected(OPTIMIZED.replace(
            "Never apply a change unless", "Never apply a change\nunless"),
            "hard-wrap")

    def test_lost_number_is_rejected(self) -> None:
        self.assert_rejected(OPTIMIZED.replace("for 3 more tools",
                                               "for more tools"),
                             "number-lost")

    def test_missing_trace_is_rejected(self) -> None:
        self.assert_rejected(OPTIMIZED, "trace-missing", trace=None)

    def test_source_change_after_plan_blocks_apply(self) -> None:
        skill = build_skill(self.root)
        self.plan(skill)
        rel = "process/sample-procedure.md"
        self.candidate(rel, OPTIMIZED, TRACE)
        self.mark_rest(rel)
        write_bytes(skill / rel, PROCEDURE + "\nA concurrent edit.\n")
        apply = run_tool("apply", str(self.stage), "--write")
        self.assertEqual(apply.returncode, 1)
        self.assertIn("skipped-source-changed", apply.stdout)
        self.assertIn("A concurrent edit.", (skill / rel).read_text("utf-8"))

    def test_plan_refuses_nonempty_stage(self) -> None:
        skill = build_skill(self.root)
        write_bytes(self.stage / "leftover.txt", "x")
        result = run_tool("plan", str(skill), "--stage", str(self.stage))
        self.assertEqual(result.returncode, 2)

    def test_apply_bumps_version_comment(self) -> None:
        skill = build_skill(self.root)
        rel = "process/sample-procedure.md"
        comment = "<!-- Version: 0.2.9 | Date: 2026-01-01 -->\n\n"
        versioned = PROCEDURE.replace("## Purpose", comment + "## Purpose")
        write_bytes(skill / rel, versioned)
        self.plan(skill)
        self.candidate(rel, versioned.replace(
            "In order to be able to run the check, you must always run",
            "You must always run"), TRACE)
        self.mark_rest(rel)
        result = run_tool("apply", str(self.stage), "--write",
                          "--bump-version-comments")
        self.assertEqual(result.returncode, 0, result.stdout)
        text = (skill / rel).read_text("utf-8")
        self.assertIn("<!-- Version: 0.3.0 | Date: ", text)
        self.assertNotIn("2026-01-01", text)
        verify = run_tool("verify", str(self.stage))
        self.assertEqual(verify.returncode, 0, verify.stdout)

    def test_propose_reports_without_editing(self) -> None:
        skill = build_skill(self.root)
        shared = ("Run the validation suite before every proposed change "
                  "set and report the result.\n")
        write_bytes(skill / "process" / "first-rule.md",
                    "# First\n\nYou are a helpful agent.\n\n" + shared)
        write_bytes(skill / "process" / "second-rule.md",
                    "# Second\n\n" + shared)
        before = (skill / "process" / "sample-procedure.md").read_bytes()
        self.plan(skill)
        result = run_tool("propose", str(self.stage))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        proposal = (self.stage / "proposal.md").read_text("utf-8")
        self.assertIn("in order to", proposal)
        self.assertIn("role-declaration", proposal)
        self.assertIn("process/second-rule.md", proposal.split(
            "## Repeated Across Files")[1])
        data = json.loads((self.stage / "proposal.json").read_text("utf-8"))
        self.assertTrue(data["cross_file_duplicates"])
        self.assertEqual(before, (skill / "process" /
                                  "sample-procedure.md").read_bytes())


if __name__ == "__main__":
    unittest.main()
