#!/usr/bin/env python3
"""Verify the required section skeletons of shared process files - read-only.

Members of a collection carry shared-surface procedure files under
process/. The member contract fixes their required sections - section names
and order, matched at any heading depth. This tool reports absent files,
missing sections, renamed sections (close matches), and out-of-order
sections per checkout.

Usage:
  python3 scripts/check-skeleton.py <dir> [<dir> ...]
  python3 scripts/check-skeleton.py <collection-root> --members

Exit statuses: 0 = inspection completed (findings may exist),
1 = no target could be inspected, 2 = usage error.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path

SKELETONS = {
    "process/skill-activation.md": [
        "Purpose", "When This Applies", "Procedure", "Enablement Response",
        "What Does Not Apply", "Relation To The Modes",
    ],
    "process/json-exchange.md": [
        "Purpose", "When To Emit", "JSON Mode Output", "Emitted Document",
        "Parameter Catalog", "Returned Document", "Autonomous Surfaces",
        "Authority", "What Does Not Apply",
    ],
    "process/operation-timing.md": [
        "Purpose", "Trigger", "Timing", "Report", "Performance Analysis",
        "Progress Heartbeat", "Agent Identity", "Coverage",
    ],
    "process/context-usage.md": [
        "Purpose", "Trigger", "Context Line", "Context Summary Table",
        "Counters", "Placement", "What Does Not Apply",
    ],
    "process/session-review.md": [
        "Purpose", "Modes", "Gather", "Findings", "Approval", "Apply",
        "Validate", "What Does Not Apply", "Relation To Maintenance",
    ],
    "process/knowledge-transfer.md": [
        "Purpose", "When This Applies", "Inputs",
        "Source Capture And Trust Boundary", "Extraction",
        "Verification And Reconciliation", "Adoption Plan", "Approval",
        "Apply", "Validate", "Report", "What Does Not Apply",
    ],
    "process/operation-catalog.md": [
        "Purpose", "When This Applies", "The Catalog", "Response",
        "What Does Not Apply",
    ],
    "process/decision-modes.md": [
        "Purpose", "Mode Selection", "The Matrix", "Resolution Precedence",
        "Autonomous Recording", "Reporting Flags", "Permission Boundary",
    ],
    "process/parallel-execution.md": [
        "Purpose", "Applicability", "Scout Contract", "Merge Discipline",
        "Provenance", "Sequential Fallback",
    ],
    "process/skill-housekeeping.md": [
        "Purpose", "Procedure", "What Does Not Apply",
    ],
    "process/self-healing.md": [
        "Purpose", "Safety Taxonomy", "The Healing Loop", "External Verifiers",
        "What Does Not Apply",
    ],
    "process/skill-development.md": [
        "Purpose", "When This Applies", "Procedure", "The Specification",
        "What Does Not Apply",
    ],
    "process/skill-update.md": [
        "Purpose", "When This Applies", "Procedure",
    ],
}

HEADING_PATTERN = re.compile(r"^#{2,3}\s+(.+?)\s*$")


def normalize(name: str) -> str:
    return re.sub(r"\s+", " ", name).strip().lower()


def section_names(path: Path) -> list[str]:
    names = []
    in_fence = False
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        match = HEADING_PATTERN.match(line)
        if match:
            names.append(match.group(1).rstrip("#").strip())
    return names


def check_file(skill: Path, relpath: str, required: list[str]) -> list[str]:
    findings = []
    path = skill / relpath
    if not path.exists():
        findings.append(f"file={relpath} absent")
        return findings
    actual = section_names(path)
    actual_norm = [normalize(name) for name in actual]
    cursor = 0
    for want in required:
        want_norm = normalize(want)
        tail = actual_norm[cursor:]
        if want_norm in tail:
            cursor += tail.index(want_norm) + 1
            continue
        earlier = actual_norm[:cursor]
        if want_norm in earlier:
            findings.append(
                f"file={relpath} out_of_order='{want}'")
            continue
        close = difflib.get_close_matches(
            want_norm, [name for name in actual_norm if name not in earlier], n=1,
            cutoff=0.75)
        if close:
            found = actual[actual_norm.index(close[0])]
            findings.append(
                f"file={relpath} renamed_section want='{want}' found='{found}'")
        else:
            findings.append(f"file={relpath} missing_section='{want}'")
    return findings


def member_roots(root: Path) -> list[Path]:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(
        path for path in skills_dir.iterdir()
        if path.is_dir() and (path / "SKILL.md").exists())


def inspect(target: Path, include_root: bool) -> int:
    roots = [target]
    if include_root:
        roots = [target] + member_roots(target)
    if not any((root / "SKILL.md").exists() for root in roots):
        print(f"skill={target} state=invalid - no SKILL.md at target")
        return 1
    total = 0
    for root in roots:
        if not (root / "SKILL.md").exists():
            continue
        name = root.name
        for relpath, required in SKELETONS.items():
            findings = check_file(root, relpath, required)
            total += len(findings)
            state = "ok" if not findings else f"findings={len(findings)}"
            print(f"skill={name} file={relpath} {state}")
            for finding in findings:
                print(f"  {finding}")
    print(f"STATUS OK files={len(SKELETONS) * len(roots)} findings={total}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("targets", nargs="+", help="skill roots to inspect")
    parser.add_argument(
        "--members", action="store_true",
        help="treat each target as a collection root and include member checkouts")
    args = parser.parse_args()
    inspected = False
    for raw in args.targets:
        target = Path(raw).resolve()
        if not target.is_dir():
            print(f"skill={raw} state=invalid - not a directory")
            continue
        inspected = True
        if inspect(target, args.members) != 0:
            return 1
    if not inspected:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
