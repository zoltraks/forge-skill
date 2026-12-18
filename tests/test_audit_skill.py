"""Tests for scripts/audit-skill.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "audit-skill.py"


def run_audit(*args: str, cwd: Path | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True, encoding="utf-8", errors="replace",
        timeout=60, cwd=str(cwd) if cwd else None,
    )


def make_skill(root: Path, name: str = "sample-skill") -> Path:
    skill = root / name
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        f'---\nname: {name}\ndescription: >-\n  A sample skill.\nlicense: MIT\n'
        'metadata:\n  version: "0.1.0"\n---\n\n# Sample\n\nSee process/notes.md.\n',
        encoding="utf-8",
    )
    (skill / "process").mkdir()
    (skill / "process" / "notes.md").write_text("# Notes\n", encoding="utf-8")
    return skill


class AuditSkillTests(unittest.TestCase):
    def test_forge_itself_audits(self) -> None:
        result = run_audit(str(REPO_ROOT))
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("STATUS OK", result.stdout)
        self.assertIn("layout=astra", result.stdout)

    def test_no_arguments_is_usage_error(self) -> None:
        result = run_audit()
        self.assertEqual(result.returncode, 2)

    def test_missing_directory_fails(self) -> None:
        result = run_audit("/nonexistent-skill-dir")
        self.assertEqual(result.returncode, 1)
        self.assertIn("state=invalid", result.stdout)

    def test_reports_orphan_and_broken_ref(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "references").mkdir()
            (skill / "references" / "unused.md").write_text("# Unused\n",
                                                          encoding="utf-8")
            result = run_audit(str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("orphan=references/unused.md", result.stdout)
            self.assertNotIn("orphan=process/notes.md", result.stdout)

    def test_openai_agent_metadata_is_not_orphan(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "agents").mkdir()
            (skill / "agents" / "openai.yaml").write_text(
                "name: sample-skill\n", encoding="utf-8",
            )
            result = run_audit(str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("orphan=agents/openai.yaml", result.stdout)

    def test_workspace_and_external_refs_become_notes(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            skill.joinpath("SKILL.md").write_text(
                "---\nname: sample-skill\ndescription: >-\n  A sample skill.\n"
                'license: MIT\nmetadata:\n  version: "0.1.0"\n---\n\n'
                "# Sample\n\nSee process/notes.md, emit work/out.md, and read "
                "settings/lucy/tools.json from the memory repository.\n",
                encoding="utf-8",
            )
            result = run_audit(str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("broken_refs=0", result.stdout)
            self.assertIn("note_ref=work/out.md (workspace)", result.stdout)
            self.assertIn("note_ref=settings/lucy/tools.json (no known root)",
                          result.stdout)

    def test_convention_addressed_record_is_not_orphan(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "docs").mkdir()
            (skill / "docs" / "changes").mkdir()
            (skill / "docs" / "changes" / "change-007-widget-fix.md").write_text(
                "# Change\n", encoding="utf-8",
            )
            skill.joinpath("SKILL.md").write_text(
                "---\nname: sample-skill\ndescription: >-\n  A sample skill.\n"
                'license: MIT\nmetadata:\n  version: "0.1.0"\n---\n\n'
                "# Sample\n\nSee process/notes.md. Shipped as change-007.\n",
                encoding="utf-8",
            )
            result = run_audit(str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertNotIn("orphan=docs/changes/change-007-widget-fix.md",
                             result.stdout)

    def test_collection_audits_root_and_members(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "my-collection"
            root.mkdir()
            (root / "SKILL.md").write_text(
                "---\nname: my-collection\ndescription: >-\n  Index.\n---\n# Index\n",
                encoding="utf-8",
            )
            make_skill(root / "skills", "member-one")
            make_skill(root / "skills", "member-two")
            result = run_audit(str(root))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("layout=collection", result.stdout)
            self.assertIn("skill=member-one", result.stdout)
            self.assertIn("skill=member-two", result.stdout)

    def test_collection_checks_its_routed_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "my-collection"
            root.mkdir()
            (root / "SKILL.md").write_text(
                "---\nname: my-collection\ndescription: Collection.\n---\n"
                "# Index\nList capabilities with [catalog](process/operation-catalog.md).\n",
                encoding="utf-8",
            )
            make_skill(root / "skills", "member-one")
            missing = run_audit(str(root))
            self.assertIn("operations_surface=missing-catalog", missing.stdout)
            catalog = root / "process" / "operation-catalog.md"
            catalog.parent.mkdir()
            catalog.write_text("# Operations Catalog\n", encoding="utf-8")
            present = run_audit("--json", str(root))
            self.assertEqual(present.returncode, 0, present.stderr)
            self.assertEqual(json.loads(present.stdout)["targets"][0]["operations_surface"], "ok")

    def test_collection_roster_tracks_missing_members_and_hashes_the_index_separately(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            root = Path(scratch) / "my-collection"
            root.mkdir()
            (root / "SKILL.md").write_text(
                "---\nname: my-collection\ndescription: Collection.\n---\n# Index\n\n"
                "| Member | Path | Purpose |\n|---|---|---|\n"
                "| Planned | `skills/member-one` | Example skill |\n",
                encoding="utf-8",
            )
            before = json.loads(run_audit("--json", str(root)).stdout)["targets"]
            self.assertEqual(before[0]["layout"], "collection")
            self.assertEqual(before[0]["members"], {"member-one": "missing"})
            make_skill(root / "skills", "member-one")
            make_skill(root / "skills", "member-two")
            after = json.loads(run_audit("--json", str(root)).stdout)["targets"]
            self.assertEqual(after[0]["members"], {
                "member-one": "present", "member-two": "unregistered",
            })
            self.assertEqual(after[0]["package_hash"], before[0]["package_hash"])
            self.assertEqual([record["name"] for record in after[1:]], ["member-one", "member-two"])

    def test_local_link_fragment_is_not_a_missing_file(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            with (skill / "SKILL.md").open("a", encoding="utf-8") as entry:
                entry.write("\nRead [notes](process/notes.md#notes) and [missing](process/other.md#setup).\n")
            result = run_audit("--json", str(skill))
            self.assertEqual(result.returncode, 0, result.stderr)
            record = json.loads(result.stdout)["targets"][0]
            self.assertEqual(record["broken_refs"], ["process/other.md"])

    def test_discover_reports_exact_duplicate(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            base = Path(scratch)
            make_skill(base / ".claude" / "skills", "dup-skill")
            twin = make_skill(base / ".agents" / "skills", "dup-skill")
            source = base / ".claude" / "skills" / "dup-skill"
            for path in source.rglob("*"):
                if path.is_file():
                    (twin / path.relative_to(source)).write_bytes(path.read_bytes())
            result = run_audit("--discover", cwd=base)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("collision=dup-skill verdict=exact-duplicate", result.stdout)



    def test_astra_missing_catalog_flagged(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "skill"
            (skill / "process").mkdir(parents=True)
            (skill / "scripts").mkdir()
            fm = "---" + chr(10) + "name: fixture" + chr(10) + "description: x" + chr(10) + "---" + chr(10)
            (skill / "SKILL.md").write_text(fm, encoding="utf-8")
            (skill / "AGENTS.md").write_text("# A" + chr(10), encoding="utf-8")
            (skill / "scripts" / "check-update.py").write_text("", encoding="utf-8")
            result = run_audit(str(skill))
            self.assertIn("operations_surface=missing-catalog", result.stdout)
            (skill / "process" / "operation-catalog.md").write_text("# C" + chr(10), encoding="utf-8")
            result = run_audit(str(skill))
            self.assertNotIn("operations_surface=", result.stdout)

    def test_load_profile_reports_surfaces(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "README.md").write_text("# Index\n",
                                                        encoding="utf-8")
            (skill / "references").mkdir()
            (skill / "references" / "evidence.md").write_text("# Evidence\n",
                                                            encoding="utf-8")
            skill.joinpath("SKILL.md").write_text(
                "---\nname: sample-skill\ndescription: >-\n  A sample skill.\n"
                'license: MIT\nmetadata:\n  version: "0.1.0"\n---\n\n'
                "# Sample\n\n## Operations\n\nDo the thing.\n",
                encoding="utf-8",
            )
            result = run_audit(str(skill), "--load-profile")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("load_profile description_chars=", result.stdout)
            self.assertIn("skill_md_bytes=", result.stdout)
            self.assertIn('section "Operations"', result.stdout)
            self.assertIn("dir_bytes", result.stdout)
            self.assertIn("process=", result.stdout)
            self.assertIn("indexes process", result.stdout)

    def test_load_profile_counts_taxonomy_dir_index(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "types").mkdir()
            (skill / "types" / "README.md").write_text("# Index\n",
                                                     encoding="utf-8")
            (skill / "types" / "sample-type.md").write_text("# Type\n",
                                                            encoding="utf-8")
            result = run_audit(str(skill), "--load-profile")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("indexes types", result.stdout)

    def test_taxonomy_dir_reference_counts_as_broken_ref(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            skill.joinpath("SKILL.md").write_text(
                "---\nname: sample-skill\ndescription: >-\n  A sample skill.\n"
                'license: MIT\nmetadata:\n  version: "0.1.0"\n---\n\n'
                "# Sample\n\nSee process/notes.md and types/missing.md.\n",
                encoding="utf-8",
            )
            result = run_audit(str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("broken_ref=types/missing.md", result.stdout)

    def test_load_profile_reports_section_maps(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "long.md").write_text(
                "# Long\n" + "".join(
                    f"## S{i}\n" + "body\n" * 30 for i in range(4)),
                encoding="utf-8")
            (skill / "process" / "noted.md").write_text(
                "# Noted\n\nRead the sections the task needs - grep the `## ` heading.\n"
                + "".join(f"## S{i}\n" + "body\n" * 30 for i in range(4)),
                encoding="utf-8")
            (skill / "process" / "mapped.md").write_text(
                "# Mapped\n\n## Contents\n\n| Section | Line |\n|---|---|\n| S0 | 10 |\n"
                + "".join(f"## S{i}\n" + "body\n" * 30 for i in range(4)),
                encoding="utf-8")
            (skill / "process" / "sectioned.md").write_text(
                "# Sectioned\n\nThis file is a sectioned reference - read the named section instead of loading it whole.\n"
                + "".join(f"## S{i}\n" + "body\n" * 30 for i in range(4)),
                encoding="utf-8")
            result = run_audit(str(skill), "--load-profile")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("section_map process/long.md", result.stdout)
            self.assertIn("map=none", result.stdout)
            self.assertIn("map=load-note", result.stdout)
            self.assertIn("map=contents", result.stdout)
            sectioned = next(row for row in result.stdout.splitlines()
                             if "section_map process/sectioned.md" in row)
            self.assertIn("map=load-note", sectioned)

    def test_load_profile_marks_exemptions_and_largest_blocks(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "examples").mkdir()
            artifact = "# Example\n" + "".join(
                f"## S{i}\n" + "body\n" * 30 for i in range(4))
            (skill / "examples" / "example.md").write_text(artifact, encoding="utf-8")
            (skill / "references" / "template").mkdir(parents=True)
            (skill / "references" / "template" / "layout.md").write_text(artifact, encoding="utf-8")
            measured = "# Measured\n\n## S0\n" + "body\n" * 40 + "".join(
                f"## S{i}\nbody\n" for i in range(1, 4)) + "## S4\n" + "body\n" * 60
            (skill / "process" / "measured.md").write_text(measured, encoding="utf-8")
            result = run_audit(str(skill), "--load-profile")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            example = next(row for row in result.stdout.splitlines()
                           if "section_map examples/example.md" in row)
            self.assertIn("exempt=artifact-directory", example)
            template = next(row for row in result.stdout.splitlines()
                            if "section_map references/template/layout.md" in row)
            self.assertIn("exempt=artifact-directory", template)
            process = next(row for row in result.stdout.splitlines()
                           if "section_map process/measured.md" in row)
            self.assertIn('largest_block="S4" 61l/', process)

    def test_load_profile_recognizes_localized_contents_headings(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            for stem, heading in (("fr", "Sommaire"), ("es", "Tabla de contenidos")):
                (skill / "process" / f"{stem}-rules.md").write_text(
                    f"# Rules\n\n## {heading}\n\n| Section | Line |\n|---|---|\n| S0 | 10 |\n"
                    + "".join(f"## S{i}\n" + "body\n" * 30 for i in range(4)),
                    encoding="utf-8")
            result = run_audit(str(skill), "--load-profile")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            for stem in ("fr", "es"):
                line = next(row for row in result.stdout.splitlines()
                            if f"section_map process/{stem}-rules.md" in row)
                self.assertIn("map=contents", line)

    def test_load_profile_ignores_fenced_headings(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            skill.joinpath("SKILL.md").write_text(
                chr(10).join([
                    "---",
                    "name: sample-skill",
                    "description: >-",
                    "  A sample skill.",
                    "license: MIT",
                    "metadata:",
                    '  version: "0.1.0"',
                    "---",
                    "",
                    "# Sample",
                    "",
                    "## Operations",
                    "",
                    "Do the thing.",
                    "",
                    "```markdown",
                    "## Template heading",
                    "```",
                ]) + chr(10),
                encoding="utf-8",
            )
            result = run_audit(str(skill), "--load-profile")
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn('section "Operations"', result.stdout)
            self.assertNotIn('section "Template heading"', result.stdout)

    def test_reports_hidden_unicode_findings(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            (skill / "process" / "notes.md").write_text(
                chr(10).join([
                    "# Notes",
                    "clean",
                    "zero" + chr(0x200B) + "width",
                    "tag" + chr(0xE0001) + "text",
                    "bidi" + chr(0x202E) + "text",
                ]) + chr(10),
                encoding="utf-8",
            )
            result = run_audit(str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("hidden_unicode=3", result.stdout)
            self.assertIn("hidden_unicode=process/notes.md:3 zero-width", result.stdout)
            self.assertIn("hidden_unicode=process/notes.md:4 unicode-tag", result.stdout)
            self.assertIn("hidden_unicode=process/notes.md:5 bidi-control", result.stdout)

    def test_clean_skill_reports_no_hidden_unicode(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            result = run_audit(str(skill))
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            self.assertIn("hidden_unicode=0", result.stdout)

    def test_load_profile_absent_without_flag(self) -> None:
        with tempfile.TemporaryDirectory() as scratch:
            skill = make_skill(Path(scratch))
            result = run_audit(str(skill))
            self.assertNotIn("load_profile", result.stdout)

    def test_load_profile_invalid_target(self) -> None:
        result = run_audit("/nonexistent-skill-dir", "--load-profile")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("load_profile", result.stdout)

if __name__ == "__main__":
    unittest.main()
