#!/usr/bin/env python3
"""Check Contents tables against actual section positions.

Line-numbered maps declare a numeric line column (`Line`, `Wiersz`, `Zeile`,
`Ligne`, or `Línea`). A row whose name matches a heading - exact, normalized
with Unicode letters kept, or a unique prefix - must point at that heading's
exact line, and every other row must sit within the tolerance of a heading. Rows stay in heading order
unless `check_contents.strict_order` is false in `scripts/tooling.json`.
Name-only maps declare no line
column; they are accepted as a separate mode and reported as NOTE because no
line anchor can drift or be re-anchored.

`--fix` rewrites line-numbered rows. Rows snap by heading name where possible
(exact, normalized, or unique prefix matches, including leading backticked
heading tokens), then fall back to the nearest heading that still follows the
previous row's anchor. Grouped rows therefore do not corrupt later anchors
when an unlisted section is inserted.

Fenced code blocks are opaque. UTF-8 and the file's existing LF/CRLF sequence
are preserved. Usage: python3 scripts/check-contents.py <file-or-directory>
[--fix] [--tolerance N]. Exit 0 means no failing drift; exit 1 reports findings
or usage failure.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path

TOLERANCE = 3
CONTENTS_HEADING = re.compile(r"^##\s+Contents\s*$")
H2_HEADING = re.compile(r"^##\s+(.+?)\s*$")
HEADING = re.compile(r"^#{2,6}\s+(.+?)\s*$")
ROW = re.compile(r"^\|\s*(.+?)\s*\|\s*(\d+)\s*\|")
TABLE_ROW = re.compile(r"^\|")
FENCE = re.compile(r"^[ ]{0,3}(`{3,}|~{3,})")
BASE_CONTENTS = {"Contents", "Spis treści", "Inhaltsverzeichnis", "Sommaire", "Tabla de contenidos"}
BASE_LINE_COLUMNS = {"line", "wiersz", "zeile", "ligne", "línea", "linea"}
BASE_EXCLUDED = {"work", ".git", "node_modules", "__pycache__"}


def fenced_flags(lines: list[str]) -> list[bool]:
    flags: list[bool] = []
    inside = False
    fence_char = ""
    fence_length = 0
    for line in lines:
        match = FENCE.match(line)
        if match and not inside:
            inside = True
            fence_char = match.group(1)[0]
            fence_length = len(match.group(1))
            flags.append(True)
            continue
        if (match and inside and match.group(1)[0] == fence_char
                and len(match.group(1)) >= fence_length
                and not line[match.end():].strip()):
            inside = False
            fence_char = ""
            fence_length = 0
            flags.append(True)
            continue
        flags.append(inside)
    return flags


def normalize_name(text: str) -> str:
    folded = text.casefold().replace("&", " and ")
    return re.sub(r"[\W_]+", "", folded)


def named_positions(name: str, by_key: dict[str, list[int]]) -> list[int]:
    """Heading lines (1-based) whose name matches a row name - exact key
    first, else a unique prefix match of at least four characters."""
    key = normalize_name(name)
    if key in by_key:
        return by_key[key]
    prefixes = [hkey for hkey in by_key
                if len(hkey) >= 4 and len(key) >= 4 and (key.startswith(hkey) or hkey.startswith(key))]
    return by_key[prefixes[0]] if len(prefixes) == 1 else []


def heading_key(name: str) -> str:
    match = re.match(r"`([^`]+)`", name)
    return normalize_name(match.group(1) if match else name)


def language_names(root: Path) -> tuple[set[str], set[str]]:
    headings = set(BASE_CONTENTS)
    line_columns = set(BASE_LINE_COLUMNS)
    languages = root / "languages"
    if not languages.is_dir():
        return headings, line_columns
    for path in sorted(languages.glob("*.md")):
        if path.name == "README.md":
            continue
        try:
            lines = path.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            continue
        flags = fenced_flags(lines)
        h2 = [line for index, line in enumerate(lines)
              if not flags[index] and H2_HEADING.match(line)]
        if len(h2) < 2:
            continue
        headings.add(H2_HEADING.match(h2[1]).group(1))
    return headings, line_columns


def fix_rows(lines: list[str], rows: list[tuple[int, str, int]],
             headings: list[tuple[int, str]], contents_at: int) -> list[str]:
    # Every heading except the Contents heading itself is a valid anchor - a
    # table may list sections above it, such as Purpose.
    listed = [(position + 1, name) for position, name in headings
              if position != contents_at]
    anchors = sorted(position for position, _ in listed)
    by_name: dict[str, list[int]] = {}
    for position, name in listed:
        by_name.setdefault(heading_key(name), []).append(position)
    out = list(lines)
    previous = 0
    for row_index, name, recorded in rows:
        key = normalize_name(name)
        named = [anchor for anchor in by_name.get(key, []) if anchor > previous]
        if not named:
            prefixes = sorted(
                hkey for hkey in by_name
                if len(hkey) >= 4 and (key.startswith(hkey) or hkey.startswith(key))
            )
            if len(prefixes) == 1:
                named = [anchor for anchor in by_name[prefixes[0]] if anchor > previous]
        if len(named) == 1:
            nearest = named[0]
        elif not named:
            candidates = [anchor for anchor in anchors if anchor > previous]
            if not candidates:
                break
            nearest = min(candidates, key=lambda anchor: (abs(anchor - recorded), anchor < recorded))
        else:
            continue
        previous = nearest - 1
        if nearest != recorded:
            match = ROW.match(out[row_index])
            if match:
                # Rewrite the digits plus their padding so the cell keeps its width.
                cell_end = match.end() - 1
                width = cell_end - match.start(2)
                replacement = str(nearest).ljust(width) if len(str(nearest)) < width else f"{nearest} "
                out[row_index] = out[row_index][:match.start(2)] + replacement + out[row_index][cell_end:]
    return out


def collect_rows(lines: list[str], fences: list[bool], contents_at: int) -> list[tuple[int, str, int]]:
    rows: list[tuple[int, str, int]] = []
    for index, line in enumerate(lines):
        if fences[index] or index <= contents_at:
            continue
        if not line.startswith("|"):
            if rows:
                break
            continue
        if re.match(r"^\|[\s\-|]+\|?$", line):
            continue
        match = ROW.match(line)
        if match:
            rows.append((index, match.group(1), int(match.group(2))))
    return rows


def raw_table_rows(lines: list[str], fences: list[bool], contents_at: int) -> list[str]:
    rows: list[str] = []
    for index, line in enumerate(lines):
        if fences[index] or index <= contents_at:
            continue
        if not TABLE_ROW.match(line):
            if rows:
                break
            continue
        rows.append(line)
        if len(rows) > 1 and not rows[-2].startswith("|"):
            break
    return rows


def table_is_name_only(lines: list[str], fences: list[bool], contents_at: int) -> bool:
    cursor = contents_at + 1
    while cursor < len(lines) and not lines[cursor].strip():
        cursor += 1
    if cursor >= len(lines) or not lines[cursor].startswith("|"):
        return False
    header = [cell.strip().lower() for cell in lines[cursor].split("|")[1:-1]]
    return not any(name in BASE_LINE_COLUMNS for name in header) and len(header) >= 2


def contents_policy(root: Path) -> dict:
    try:
        data = json.loads((root / "scripts" / "tooling.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    config = data.get("check_contents", {}) if isinstance(data, dict) else {}
    return config if isinstance(config, dict) else {}


def inspect_file(path: Path, root: Path, fix: bool = False,
                 tolerance: int = TOLERANCE) -> tuple[list[str], list[str], bool]:
    relative = path.relative_to(root) if path.is_relative_to(root) else path
    try:
        raw = path.read_bytes()
        crlf = b"\r\n" in raw
        lines = raw.decode("utf-8").splitlines()
    except (OSError, UnicodeDecodeError):
        return [f"{relative}: file is not readable as UTF-8"], [], False
    fences = fenced_flags(lines)
    headings_names, _ = language_names(root)
    contents_at = next(
        (index for index, line in enumerate(lines)
         if not fences[index] and (
             CONTENTS_HEADING.match(line)
             or (H2_HEADING.match(line) and H2_HEADING.match(line).group(1) in headings_names)
         )),
        None,
    )
    if contents_at is None:
        return [], [], False
    if table_is_name_only(lines, fences, contents_at):
        return [], [f"{relative}: contents table is name-only - no line column declared"], True

    headings = [(index, match.group(1)) for index, line in enumerate(lines)
                if not fences[index] and (match := HEADING.match(line))]
    rows = collect_rows(lines, fences, contents_at)
    if not rows:
        return [f"{relative}: Contents section has no line-numbered rows"], [], True
    issues: list[str] = []
    if fix:
        out = fix_rows(lines, rows, headings, contents_at)
        if out != lines:
            eol = "\r\n" if crlf else "\n"
            path.write_bytes((eol.join(out) + eol).encode("utf-8"))
            lines = out
            fences = fenced_flags(lines)
            rows = collect_rows(lines, fences, contents_at)
    after_contents = [(index, name) for index, name in headings if index > contents_at]
    policy = contents_policy(root)
    strict_order = bool(policy.get("strict_order", True))
    strict_missing = bool(policy.get("strict_missing"))
    by_key: dict[str, list[int]] = {}
    for position, heading in headings:
        if position != contents_at:
            by_key.setdefault(heading_key(heading), []).append(position + 1)
    previous_heading_line = -1
    for row_index, name, recorded in rows:
        named = named_positions(name, by_key)
        # A row whose name resolves to a heading must point at it exactly -
        # the drift tolerance applies only to rows no heading name matches.
        if named and recorded not in named:
            actual = min(named, key=lambda line: abs(line - recorded))
            issues.append(
                f"{relative}: Contents row '{name}' records line {recorded} but its heading is at line {actual}"
            )
            continue
        nearby = [position for position, _ in headings
                  if abs(position + 1 - recorded) <= tolerance]
        if not nearby:
            nearest = min(after_contents, key=lambda item: abs(item[0] + 1 - recorded), default=None)
            hint = f", nearest heading is '{nearest[1]}' at line {nearest[0] + 1}" if nearest else ""
            issues.append(
                f"{relative}: Contents row '{name}' records line {recorded} but no section heading exists within {tolerance} lines{hint}"
            )
            continue
        anchor = min(nearby, key=lambda position: (abs(position + 1 - recorded), position))
        if strict_order and anchor <= previous_heading_line:
            issues.append(
                f"{relative}: Contents row '{name}' line {recorded} points at a section that precedes the previous row's section"
            )
        previous_heading_line = max(previous_heading_line, anchor)
    first_recorded = rows[0][2]
    for position, heading in after_contents:
        if strict_missing and position + 1 < first_recorded - tolerance:
            issues.append(
                f"{relative}: section '{heading}' at line {position + 1} is missing from the Contents table"
            )
    return issues, [], True


def check_file(path: Path, root: Path, fix: bool = False) -> list[str]:
    return inspect_file(path, root, fix)[0]


def load_exclusions(root: Path) -> set[str]:
    path = root / "scripts" / "tooling.json"
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return set()
    config = data.get("check_contents", {}) if isinstance(data, dict) else {}
    values = config.get("excluded_dirs", []) if isinstance(config, dict) else []
    return {item for item in values if isinstance(item, str)} if isinstance(values, list) else set()


def markdown_files(root: Path) -> list[Path]:
    excluded = BASE_EXCLUDED | load_exclusions(root)
    found = []
    for base, directories, names in os.walk(root):
        directories[:] = sorted(name for name in directories if name not in excluded)
        found.extend(Path(base) / name for name in names if name.endswith(".md"))
    return sorted(found)


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check Contents-table anchors against section headings.")
    parser.add_argument("path", nargs="?", default=".", help="Markdown file or skill directory")
    parser.add_argument("--fix", action="store_true", help="re-anchor eligible line-numbered rows")
    parser.add_argument("--tolerance", type=int, default=TOLERANCE, help="allowed line drift (default: 3)")
    args = parser.parse_args(argv)
    root = Path(args.path).resolve()
    if not root.exists():
        print(f"FAIL path does not exist: {root}")
        return 1
    targets = [root] if root.is_file() else markdown_files(root)
    label_root = root
    if root.is_file():
        label_root = root.parent
        for candidate in (root.parent, *root.parents):
            if (candidate / "SKILL.md").is_file() and (candidate / "scripts").is_dir():
                label_root = candidate
                break
    issues: list[str] = []
    notes: list[str] = []
    checked = 0
    for path in targets:
        file_issues, file_notes, has_table = inspect_file(path, label_root, args.fix, args.tolerance)
        issues.extend(file_issues)
        notes.extend(file_notes)
        checked += int(has_table)
    for note in notes:
        print(f"NOTE {note}")
    if issues:
        for issue in issues:
            print(f"FAIL {issue}")
        print(f"{len(issues)} issue(s) found")
        return 1
    suffix = f" ({len(notes)} note(s))" if notes else ""
    print(f"PASS {checked} contents table(s) verified{suffix}")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
