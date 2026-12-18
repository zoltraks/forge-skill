#!/usr/bin/env python3
"""Inventory and audit one or more skill directories - read-only.

Reports per-skill facts: layout, lifecycle state, file inventory, package
hash, referenced-path resolution, orphans, line counts, and a rough token
estimate. With --discover it additionally scans the platform roots table and
reports cross-root duplicates, stale twins, and name collisions.

Never writes, never executes target scripts, never fetches.

Usage:
  python3 scripts/audit-skill.py <dir> [<dir> ...] [--load-profile] [--json]
  python3 scripts/audit-skill.py --discover [--json]
  python3 scripts/audit-skill.py <dir> ... --discover

Exit statuses: 0 = inspection completed (findings may exist), 1 = no target
could be inspected, 2 = usage error.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

REFERENCE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9:/])([A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+\.(?:md|py|json|txt))(?![A-Za-z0-9])"
)
LINK_PATTERN = re.compile(r"\]\(([^)]+)\)")
MEMBER_ROW = re.compile(r"(?m)^\|[^\n|]*\|\s*`?skills/([a-z0-9]+(?:-[a-z0-9]+)*)`?\s*\|")

IGNORED_NAMES = {".git", "work", "__pycache__", ".DS_Store"}
RESOURCE_DIRS = {"process", "references", "scripts", "templates", "docs",
                 "evals", "assets", "resources", "examples",
                 "types", "languages", "translations", "scopes", "conventions",
                 "principles", "sections", "orchestrations", "practices",
                 "assessment", "synthesis", "agents"}
RULE_DIRS = {".cursor/rules", ".kilocode/rules"}

PLATFORM_ROOTS = [
    ("claude-code", "project", ".claude/skills"),
    ("claude-code", "user", "~/.claude/skills"),
    ("codex", "project", ".agents/skills"),
    ("codex", "user", "~/.agents/skills"),
    ("cursor", "project", ".cursor/rules"),
    ("antigravity", "user", "~/.gemini/antigravity/skills"),
    ("kilo-code", "project", ".kilocode/rules"),
    ("windsurf", "project", ".windsurf/skills"),
    ("windsurf", "user", "~/.windsurf/skills"),
    ("opencode", "project", ".opencode/skills"),
    ("opencode", "user", "~/.opencode/skills"),
]

MAX_DISCOVER_DEPTH = 6
CHARS_PER_TOKEN = 4

FENCE_PATTERN = re.compile(r"^[ ]{0,3}(```+|~~~+)")
HEADING_PATTERN = re.compile(r"^## ")
# Localized Contents headings for every language the collection authors in (EN/PL/DE/FR/ES).
CONTENTS_PATTERN = re.compile(
    r"^## (Contents|Spis treści|Inhaltsverzeichnis|Sommaire|Table des matières"
    r"|Tabla de contenidos|Índice)\s*$"
)
LOAD_NOTE_PATTERN = re.compile(
    r"(?i)(?:grep[^\n]*`##|sections? the task needs|read (?:only )?the sections?"
    r"|sectioned reference|then\s+(?:consult|load|open|carry)[^\n]*\bonly\b"
    r"|instead of loading it whole|never load[^\n]*\bwhole\b)"
)
SECTION_MAP_MIN_LINES = 100
SECTION_MAP_MIN_SECTIONS = 3


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    try:
        digest.update(path.read_bytes())
    except OSError:
        return "unreadable"
    return digest.hexdigest()


def list_files(root: Path, exclude_members: bool = False) -> list[Path]:
    files: list[Path] = []
    for current, dirs, names in os.walk(root, followlinks=False):
        dirs[:] = [d for d in dirs if d not in IGNORED_NAMES]
        base = Path(current)
        if exclude_members and base == root / "skills":
            dirs.clear()
        for name in names:
            if name in IGNORED_NAMES:
                continue
            files.append(base / name)
    return sorted(files)


def package_hash(root: Path, files: list[Path]) -> str:
    digest = hashlib.sha256()
    for path in files:
        relative = path.relative_to(root).as_posix()
        digest.update(relative.encode("utf-8"))
        digest.update(b"\0")
        digest.update(sha256_file(path).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


ZERO_WIDTH_CODEPOINTS = {0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF}


def hidden_unicode_class(char: str) -> str | None:
    code = ord(char)
    if code in ZERO_WIDTH_CODEPOINTS:
        return "zero-width"
    if 0x202A <= code <= 0x202E or 0x2066 <= code <= 0x2069:
        return "bidi-control"
    if 0xE0000 <= code <= 0xE007F:
        return "unicode-tag"
    return None


def hidden_unicode_findings(root: Path, files: list[Path]) -> list[str]:
    findings: list[str] = []
    for path in files:
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        relative = path.relative_to(root).as_posix()
        for line_number, line in enumerate(text.splitlines(), 1):
            classes = {hidden_unicode_class(char) for char in line}
            classes.discard(None)
            if classes:
                findings.append(f"{relative}:{line_number} {','.join(sorted(classes))}")
    return findings


def parse_frontmatter(text: str) -> dict[str, str]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
    if not match:
        return {}
    fields: dict[str, str] = {}
    current_map: str | None = None
    lines = match.group(1).splitlines()
    index = 0
    while index < len(lines):
        line = lines[index]
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        if line.startswith("  "):
            sub = re.match(r"^\s+([A-Za-z][A-Za-z0-9-]*):\s*(.*)$", line)
            if current_map and sub:
                fields[f"{current_map}.{sub.group(1)}"] = sub.group(2).strip().strip('"').strip("'")
            index += 1
            continue
        field = re.match(r"^([A-Za-z][A-Za-z0-9-]*):(?:\s*(.*))?$", line)
        if not field:
            index += 1
            continue
        key, value = field.group(1), field.group(2) or ""
        if value in {">-", ">", "|-", "|"}:
            parts: list[str] = []
            index += 1
            while index < len(lines) and (lines[index].startswith("  ") or not lines[index].strip()):
                parts.append(lines[index][2:] if lines[index].startswith("  ") else "")
                index += 1
            fields[key] = (" " if value.startswith(">") else "\n").join(parts).strip()
            current_map = None
            continue
        current_map = key if value == "" else None
        fields[key] = value.strip().strip('"').strip("'")
        index += 1
    return fields


def collection_members(root: Path, text: str) -> dict[str, str]:
    declared = set(MEMBER_ROW.findall(text))
    members = root / "skills"
    present = {child.name for child in members.iterdir()
               if child.is_dir() and (child / "SKILL.md").is_file()} if members.is_dir() else set()
    if not declared:
        return dict.fromkeys(sorted(present), "present")
    states = dict.fromkeys(declared - present, "missing")
    states.update(dict.fromkeys(declared & present, "present"))
    states.update(dict.fromkeys(present - declared, "unregistered"))
    return dict(sorted(states.items()))


def detect_layout(root: Path, members: dict[str, str]) -> str:
    if members:
        return "collection"
    if (root / ".claude-plugin" / "plugin.json").is_file():
        return "plugin"
    if (root / "AGENTS.md").is_file() and (root / "scripts" / "check-update.py").is_file():
        return "astra"
    return "spec"


def referenced_paths(body: str) -> set[str]:
    references = set(REFERENCE_PATTERN.findall(body))
    references.update(
        match.group(1).split("#", 1)[0]
        for match in LINK_PATTERN.finditer(body)
        if not match.group(1).startswith(("http://", "https://", "#", "mailto:"))
    )
    return references


def section_map_exemption(path: Path, lines: list[str]) -> str | None:
    """Return the navigation-policy exemption evidenced by a file, if any."""
    parts = {part.casefold() for part in path.parts}
    if "templates" in parts or "template" in parts or "examples" in parts:
        return "artifact-directory"
    if path.name.casefold().startswith("changelog"):
        return "changelog"
    opening = "\n".join(lines[:12])
    if re.search(r"(?i)<!--\s*(?:auto-)?(?:automatically )?generated", opening):
        return "generated-artifact"
    if re.search(r"(?im)^\s*(?:generated by|auto-generated|automatically generated|do not edit)\b", opening):
        return "generated-artifact"
    return None


def section_map_state(path: Path, relative: Path | None = None) -> dict | None:
    """One long Markdown file's section-map state, or None when it is not a candidate.

    A candidate is a file over SECTION_MAP_MIN_LINES carrying at least
    SECTION_MAP_MIN_SECTIONS `## ` headings - the shape the `missing-section-map`
    finding class gates on. The reported `map` is `contents`, `load-note`,
    `contents+load-note`, or `none`; fenced code blocks are opaque.
    `largest_block_*` measures the biggest segment between headings at levels
    two through six, giving the diagnosis stage concrete oversize-section
    evidence without treating the practical host read window as a hard limit.
    """
    try:
        raw_lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
    except (OSError, UnicodeDecodeError):
        return None
    lines = [line.rstrip("\r\n") for line in raw_lines]
    if len(lines) <= SECTION_MAP_MIN_LINES:
        return None
    sections = 0
    has_contents = False
    has_note = False
    fenced = False
    fence_char = ""
    fence_length = 0
    heading_positions: list[tuple[int, str]] = []
    for index, line in enumerate(lines):
        match = FENCE_PATTERN.match(line)
        if fenced:
            if match and match.group(1)[0] == fence_char and len(match.group(1)) >= fence_length:
                fenced = False
            continue
        if match:
            fenced = True
            fence_char = match.group(1)[0]
            fence_length = len(match.group(1))
            continue
        heading = re.match(r"^#{2,6}\s+(.+?)\s*$", line)
        if heading:
            heading_positions.append((index, heading.group(1)))
        if HEADING_PATTERN.match(line):
            sections += 1
            if CONTENTS_PATTERN.match(line):
                has_contents = True
        elif not has_note and LOAD_NOTE_PATTERN.search(line):
            has_note = True
    if sections < SECTION_MAP_MIN_SECTIONS:
        return None
    state = "+".join(part for part, present in
                     (("contents", has_contents), ("load-note", has_note)) if present)
    result = {"lines": len(lines), "sections": sections, "map": state or "none"}
    exemption = section_map_exemption(relative or path, lines)
    if exemption:
        result["exempt"] = exemption
    if heading_positions:
        largest_heading = ""
        largest_lines = 0
        largest_bytes = 0
        for position, (start, heading) in enumerate(heading_positions):
            end = (heading_positions[position + 1][0]
                   if position + 1 < len(heading_positions) else len(lines))
            block_lines = end - start
            block_bytes = sum(len(raw_lines[line].encode("utf-8")) for line in range(start, end))
            if (block_bytes, block_lines) > (largest_bytes, largest_lines):
                largest_heading = heading
                largest_lines = block_lines
                largest_bytes = block_bytes
        result["largest_block_heading"] = largest_heading
        result["largest_block_lines"] = largest_lines
        result["largest_block_bytes"] = largest_bytes
    return result


def load_profile(root: Path, text: str, files: list[Path]) -> dict:
    """Per-surface context-load metrics for one skill - read-only."""
    profile: dict = {"skill_md_bytes": len(text.encode("utf-8")),
                     "sections": [], "dir_bytes": {}, "indexes": [],
                     "section_maps": {}}
    current = "(prelude)"
    sizes: dict[str, int] = {}
    fenced = False
    fence_char = ""
    fence_length = 0
    for line in text.splitlines(keepends=True):
        match = FENCE_PATTERN.match(line)
        if fenced:
            sizes[current] = sizes.get(current, 0) + len(line.encode("utf-8"))
            if match and match.group(1)[0] == fence_char and len(match.group(1)) >= fence_length:
                fenced = False
            continue
        if match:
            fenced = True
            fence_char = match.group(1)[0]
            fence_length = len(match.group(1))
            sizes[current] = sizes.get(current, 0) + len(line.encode("utf-8"))
            continue
        if line.startswith("## "):
            current = line[3:].strip()
        sizes[current] = sizes.get(current, 0) + len(line.encode("utf-8"))
    profile["sections"] = [{"section": key, "bytes": value}
                           for key, value in sizes.items()]
    for path in files:
        if path.suffix not in {".md", ".py", ".json", ".txt", ".template"}:
            continue
        relative = path.relative_to(root)
        bucket = relative.parts[0] if len(relative.parts) > 1 else "(root)"
        try:
            size = len(path.read_bytes())
        except OSError:
            continue
        profile["dir_bytes"][bucket] = profile["dir_bytes"].get(bucket, 0) + size
    profile["indexes"] = sorted(
        directory for directory in RESOURCE_DIRS
        if (root / directory).is_dir() and (root / directory / "README.md").is_file()
    )
    for path in files:
        if path.suffix != ".md":
            continue
        relative = path.relative_to(root)
        state = section_map_state(path, relative)
        if state:
            profile["section_maps"][relative.as_posix()] = state
    return profile


def audit_skill(root: Path, with_profile: bool = False) -> dict:
    record: dict = {
        "path": str(root),
        "name": root.name,
        "layout": "unknown",
        "state": "invalid",
        "files": 0,
        "lines": 0,
        "tokens_estimate": 0,
        "package_hash": "",
        "broken_refs": [],
        "note_refs": [],
        "orphans": [],
        "operations_surface": "unknown",
        "hidden_unicode": [],
    }
    skill_file = root / "SKILL.md"
    if not root.is_dir() or not skill_file.is_file():
        return record
    try:
        text = skill_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return record

    fields = parse_frontmatter(text)
    if fields.get("name"):
        record["name"] = fields["name"]
    members = collection_members(root, text)
    record["layout"] = detect_layout(root, members)
    if members:
        record["members"] = members
    if record["layout"] == "astra":
        record["operations_surface"] = (
            "ok" if (root / "process" / "operation-catalog.md").is_file()
            else "missing-catalog"
        )
    elif record["layout"] == "collection" and "process/operation-catalog.md" in referenced_paths(text):
        record["operations_surface"] = (
            "ok" if (root / "process" / "operation-catalog.md").is_file()
            else "missing-catalog"
        )
    else:
        has_enum = re.search(
            r"(?im)^\s*(#+\s*.*operations|\|\s*operation\b)", text
        )
        record["operations_surface"] = "ok" if has_enum else "unstated"

    files = list_files(root, exclude_members=bool(members))
    record["files"] = len(files)
    record["package_hash"] = package_hash(root, files)
    record["hidden_unicode"] = hidden_unicode_findings(root, files)

    for relative in sorted(referenced_paths(text)):
        candidate = Path(relative.replace("\\", "/"))
        if candidate.is_absolute() or ".." in candidate.parts:
            record["broken_refs"].append(f"{relative} (escapes root)")
            continue
        if not (root / candidate).is_file():
            first = candidate.parts[0] if candidate.parts else ""
            if first == "work":
                record["note_refs"].append(f"{relative} (workspace)")
            elif first and first not in RESOURCE_DIRS:
                record["note_refs"].append(f"{relative} (no known root)")
            else:
                record["broken_refs"].append(relative)

    corpus = text
    for path in files:
        if path.suffix == ".md" and path != skill_file:
            try:
                corpus += "\n" + path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
    for path in files:
        relative = path.relative_to(root)
        if relative.parts[0] not in RESOURCE_DIRS or relative.name == "README.md":
            continue
        if relative.as_posix() == "agents/openai.yaml":
            continue
        if relative.as_posix() not in corpus and path.stem not in corpus:
            convention = re.match(r"([a-z]+-\d+)\b", path.stem)
            if convention and re.search(
                rf"\b{re.escape(convention.group(1))}\b", corpus
            ):
                continue
            record["orphans"].append(relative.as_posix())

    body_chars = len(text)
    total_chars = len(text)
    lines = len(text.splitlines())
    for path in files:
        if path != skill_file and path.suffix in {".md", ".py", ".json", ".txt", ".template"}:
            try:
                content = path.read_text(encoding="utf-8")
            except (OSError, UnicodeDecodeError):
                continue
            total_chars += len(content)
    record["lines"] = lines
    record["body_tokens_estimate"] = body_chars // CHARS_PER_TOKEN
    record["tokens_estimate"] = total_chars // CHARS_PER_TOKEN
    record["state"] = "active" if fields.get("name") and fields.get("description") else "invalid"
    if fields:
        record["description_chars"] = len(fields.get("description", ""))
    if with_profile:
        record["load_profile"] = load_profile(root, text, files)
    return record


def discover_roots() -> list[dict]:
    found: list[dict] = []
    cwd = Path.cwd()
    for platform, scope, relative in PLATFORM_ROOTS:
        root = Path(relative).expanduser() if scope == "user" else cwd / relative
        if not root.is_dir():
            continue
        if relative in RULE_DIRS:
            rules = sorted(p for p in root.iterdir()
                           if p.is_file() and p.suffix in {".md", ".mdc"})
            for rule in rules:
                found.append({"kind": "rule", "platform": platform, "scope": scope,
                              "path": str(rule), "name": rule.stem})
            continue
        root_depth = len(root.parts)
        for current, dirs, _names in os.walk(root, followlinks=False):
            dirs[:] = [d for d in dirs if d not in IGNORED_NAMES]
            if len(Path(current).parts) - root_depth >= MAX_DISCOVER_DEPTH:
                dirs[:] = []
            skill_file = Path(current) / "SKILL.md"
            if skill_file.is_file() and not skill_file.is_symlink():
                found.append({"kind": "skill", "platform": platform, "scope": scope,
                              "path": current})
    return found


def collision_verdicts(entries: list[dict]) -> list[dict]:
    groups: dict[str, list[dict]] = {}
    for entry in entries:
        if entry.get("kind") != "skill":
            continue
        record = audit_skill(Path(entry["path"]))
        entry.update(record)
        groups.setdefault(record["name"], []).append(entry)
    verdicts: list[dict] = []
    for name, members in sorted(groups.items()):
        if len(members) < 2:
            continue
        hashes = {member["package_hash"] for member in members}
        verdict = "exact-duplicate" if len(hashes) == 1 else "divergent-copies"
        copies = [{"path": member["path"],
                   "hash": member["package_hash"][:16],
                   "files": member["files"],
                   "mtime": datetime.fromtimestamp(
                       Path(member["path"]).stat().st_mtime,
                       tz=timezone.utc).isoformat(timespec="seconds")}
                  for member in members]
        verdicts.append({"name": name, "verdict": verdict, "copies": copies})
    return verdicts


def audit_target(raw: str, with_profile: bool = False) -> list[dict]:
    root = Path(raw).resolve()
    if not root.is_dir():
        return [{"path": str(root), "name": root.name, "state": "invalid",
                 "error": "directory does not exist"}]
    index = audit_skill(root, with_profile)
    return [index, *(audit_skill(root / "skills" / name, with_profile)
                     for name, state in index.get("members", {}).items() if state != "missing")]


def print_record(record: dict) -> None:
    base = (f"skill={record.get('name', '?')} path={record.get('path', '?')} "
            f"layout={record.get('layout', '?')} state={record.get('state', '?')}")
    if record.get("state") == "invalid":
        print(f"{base} error={record.get('error', 'missing or unreadable SKILL.md')}")
        return
    print(f"{base} files={record['files']} lines={record['lines']} "
          f"body_tokens~{record['body_tokens_estimate']} "
          f"package_tokens~{record['tokens_estimate']} "
          f"package_hash={record['package_hash'][:16]} "
          f"broken_refs={len(record['broken_refs'])} orphans={len(record['orphans'])} "
          f"hidden_unicode={len(record['hidden_unicode'])}")
    for ref in record["broken_refs"]:
        print(f"  broken_ref={ref}")
    for ref in record["note_refs"]:
        print(f"  note_ref={ref}")
    for orphan in record["orphans"]:
        print(f"  orphan={orphan}")
    for finding in record["hidden_unicode"]:
        print(f"  hidden_unicode={finding}")
    for name, state in record.get("members", {}).items():
        print(f"  member={name} state={state}")
    if record["operations_surface"] not in ("ok", "unknown"):
        print(f"  operations_surface={record['operations_surface']}")
    profile = record.get("load_profile")
    if profile:
        print(f"  load_profile description_chars={record.get('description_chars', 0)} "
              f"skill_md_bytes={profile['skill_md_bytes']} "
              f"skill_md_lines={record['lines']}")
        for section in profile["sections"]:
            print(f"  section \"{section['section']}\" {section['bytes']}b")
        totals = " ".join(f"{name}={size}b" for name, size
                          in sorted(profile["dir_bytes"].items()))
        print(f"  dir_bytes {totals}")
        print(f"  indexes {','.join(profile['indexes']) or 'none'}")
        for name, state in sorted(profile["section_maps"].items()):
            detail = (f"  section_map {name} lines={state['lines']} "
                      f"sections={state['sections']} map={state['map']}")
            if "exempt" in state:
                detail += f" exempt={state['exempt']}"
            if "largest_block_bytes" in state:
                detail += (f" largest_block=\"{state['largest_block_heading']}\" "
                           f"{state['largest_block_lines']}l/{state['largest_block_bytes']}b")
            print(detail)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("targets", nargs="*", help="skill or collection directories")
    parser.add_argument("--discover", action="store_true",
                        help="scan the platform roots table for skills and rule artifacts")
    parser.add_argument("--load-profile", action="store_true",
                        help="emit per-surface load metrics for explicit targets: "
                             "description size, SKILL.md section bytes, directory "
                             "totals, index presence, and section-map state for "
                             "long Markdown files")
    parser.add_argument("--json", action="store_true", help="emit JSON instead of key=value lines")
    args = parser.parse_args()

    if not args.targets and not args.discover:
        parser.print_usage(sys.stderr)
        return 2

    inspected = 0
    report: dict = {"generated": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                    "targets": [], "discovery": [], "collisions": []}

    for raw in args.targets:
        records = audit_target(raw, args.load_profile)
        report["targets"].extend(records)
        if not args.json:
            for record in records:
                print_record(record)
        inspected += sum(1 for r in records if r.get("state") != "invalid" or "error" not in r)

    if args.discover:
        entries = discover_roots()
        for entry in entries:
            if entry["kind"] == "skill":
                entry.update(audit_skill(Path(entry["path"])))
        report["discovery"] = entries
        report["collisions"] = collision_verdicts(entries)
        if not args.json:
            for entry in entries:
                if entry["kind"] == "rule":
                    print(f"rule={entry['name']} platform={entry['platform']} "
                          f"scope={entry['scope']} path={entry['path']}")
                else:
                    print(f"found={entry['name']} platform={entry['platform']} "
                          f"scope={entry['scope']} state={entry['state']} path={entry['path']}")
            for verdict in report["collisions"]:
                print(f"collision={verdict['name']} verdict={verdict['verdict']} "
                      f"copies={len(verdict['copies'])}")
                for copy in verdict["copies"]:
                    print(f"  copy={copy['path']} hash={copy['hash']} "
                          f"files={copy['files']} mtime={copy['mtime']}")

    total = len(report["targets"]) + sum(1 for e in report["discovery"] if e["kind"] == "skill")
    if args.json:
        print(json.dumps(report, indent=2, sort_keys=True))
    else:
        print(f"STATUS OK skills={total} collisions={len(report['collisions'])}")

    return 0 if (inspected or args.discover) else 1


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
