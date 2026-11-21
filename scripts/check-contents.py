#!/usr/bin/env python3
"""Check `## Contents` table line numbers against actual `## ` section positions.

Scope:
  - Every Markdown file carrying a `## Contents`, `## Spis treści`, or
    `## Inhaltsverzeichnis` section is checked by map shape: a table declaring a
    numeric `Line`, `Wiersz`, or `Zeile` column has each row's stated line number
    verified within `--tolerance` of a document-level `## ` heading, while a
    name-only map - no line column declared - reports a single NOTE and stays
    unverified, per the name-only-map convention. Only line-numbered maps can
    drift-anchor.
  - `--fix` re-anchors the Line column instead of only reporting: a table is
    rewritten only when it declares a line column and its data-row count equals
    the document's `## ` heading count minus the Contents heading itself, so
    grouped-row and name-only tables are skipped
    rather than corrupted. Rewrite the affected tables with `scripts/format-table.py`
    afterwards to restore column alignment.
  - Fenced code blocks are opaque: example tables and headings inside fences, such
    as the ` ```markdown ` sample in `docs/STYLE.md`, are payload, not structure.
  - Matching is positional, not by section name: row labels are abbreviated (for
    example "How To Use" stands for "How To Use This Skill"), so only the stated
    line numbers are verified.

Payload files under `templates/` are example artifacts, and `work/` holds scratch
material - neither is scanned. Run the tool against a skill target's resource
directories (`process/`, `references/`) or the skill root to cover every bundled
document.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path


FENCE = re.compile(r"^[ ]{0,3}(```+|~~~+)")
HEADING = re.compile(r"^## ")
CONTENTS_HEADING = re.compile(r"^## (Contents|Spis treści|Inhaltsverzeichnis)\s*$")
TABLE_ROW = re.compile(r"^\|")
LINE_COLUMNS = {"line", "wiersz", "zeile"}

EXCLUDED_DIRS = ("templates", "work")


def document_lines(text: str) -> list[tuple[int, str]]:
    """Return (line_number, line) pairs outside fenced code blocks."""
    pairs: list[tuple[int, str]] = []
    fenced = False
    fence_char = ""
    fence_length = 0
    for number, line in enumerate(text.splitlines(), start=1):
        match = FENCE.match(line)
        if fenced:
            if match and match.group(1)[0] == fence_char and len(match.group(1)) >= fence_length:
                fenced = False
            continue
        if match:
            fenced = True
            fence_char = match.group(1)[0]
            fence_length = len(match.group(1))
            continue
        pairs.append((number, line))
    return pairs


def cells(row: str) -> list[str]:
    return [cell.strip() for cell in row.split("|")[1:-1]]


def contents_tables(
    lines: list[tuple[int, str]],
) -> list[tuple[int, list[tuple[int, str]]]]:
    """Return (contents-heading line, rows) for every table under a Contents heading."""
    tables: list[tuple[int, list[tuple[int, str]]]] = []
    for index, (heading_number, line) in enumerate(lines):
        if not CONTENTS_HEADING.match(line):
            continue
        cursor = index + 1
        while cursor < len(lines) and not lines[cursor][1].strip():
            cursor += 1
        rows: list[tuple[int, str]] = []
        while cursor < len(lines) and TABLE_ROW.match(lines[cursor][1]):
            rows.append(lines[cursor])
            cursor += 1
        if len(rows) >= 3:
            tables.append((heading_number, rows))
    return tables


def cell_spans(row: str) -> list[tuple[int, int]]:
    """Return (start, end) spans of each cell's inner text between pipes."""
    spans: list[tuple[int, int]] = []
    start = row.find("|") + 1
    while True:
        end = row.find("|", start)
        if end == -1:
            break
        spans.append((start, end))
        start = end + 1
    return spans


def rewrite_line_cell(row: str, column: int, value: str) -> str:
    """Replace one cell's inner text, keeping the cell's current width when it fits."""
    spans = cell_spans(row)
    if column >= len(spans):
        return row
    start, end = spans[column]
    inner = end - start
    text = value if len(value) <= inner - 2 else value[: inner - 2]
    padded = f" {text:<{inner - 2}} " if len(value) <= inner - 2 else f" {text} "
    return row[:start] + padded + row[end:]


def check_file(
    source: Path,
    label: str,
    tolerance: int,
    findings: list[tuple[str, str]],
    fix: bool,
) -> tuple[bool, dict[int, str] | None]:
    """Check one file; with fix, return {line_number: rewritten row} when eligible."""
    try:
        text = source.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        findings.append(("FAIL", f"{label}: file is not UTF-8"))
        return False, None

    lines = document_lines(text)
    heading_lines = [number for number, line in lines if HEADING.match(line)]
    tables = contents_tables(lines)
    if not tables:
        return False, None

    rewrites: dict[int, str] = {}
    for contents_heading, rows in tables:
        header = cells(rows[0][1])
        column: int | None = None
        for position, name in enumerate(header):
            if name.lower() in LINE_COLUMNS:
                column = position
                break
        data_rows = rows[2:]

        if column is None:
            findings.append(
                ("NOTE", f"{label}:{rows[0][0]}: contents table is name-only - "
                         "no line column declared, nothing to verify or re-anchor")
            )
            continue

        if fix:
            eligible = [n for n in heading_lines if n != contents_heading]
            if len(data_rows) == len(eligible):
                for (row_number, row), target in zip(data_rows, eligible):
                    new_row = rewrite_line_cell(row, column, str(target))
                    if new_row != row:
                        rewrites[row_number] = new_row
                continue
            findings.append(
                ("FAIL", f"{label}:{rows[0][0]}: contents table skipped by --fix "
                         f"({len(data_rows)} rows vs {len(eligible)} `## ` headings)")
            )

        for row_number, row in data_rows:
            row_cells = cells(row)
            if len(row_cells) <= column:
                findings.append(
                    ("FAIL", f"{label}:{row_number}: contents row has no line column: {row}")
                )
                continue
            stated = row_cells[column]
            if not stated.isdigit():
                findings.append(
                    ("FAIL", f"{label}:{row_number}: contents row has no numeric line: "
                             f"{row_cells[0]}")
                )
                continue
            target = int(stated)
            if not heading_lines:
                findings.append(
                    ("FAIL", f"{label}:{row_number}: contents entry '{row_cells[0]}' points at "
                             f"line {target} but the file has no `## ` sections")
                )
                continue
            nearest = min(heading_lines, key=lambda heading: abs(heading - target))
            if abs(nearest - target) > tolerance:
                findings.append(
                    ("FAIL", f"{label}:{row_number}: contents entry '{row_cells[0]}' points at "
                             f"line {target}, nearest `## ` section is at line {nearest}")
                )
    return True, (rewrites or None)


def main() -> int:
    paths: list[str] = []
    tolerance = 3
    fix = False
    iterator = iter(sys.argv[1:])
    for argument in iterator:
        if argument == "--tolerance":
            tolerance = int(next(iterator))
        elif argument.startswith("--tolerance="):
            tolerance = int(argument.split("=", 1)[1])
        elif argument == "--fix":
            fix = True
        else:
            paths.append(argument)

    if len(paths) != 1:
        print("Usage: python scripts/check-contents.py <file-or-directory> [--tolerance N] [--fix]")
        return 1

    target = Path(paths[0]).resolve()
    if target.is_file():
        sources = [target]
        root = target.parent
    elif target.is_dir():
        sources = sorted(target.rglob("*.md"))
        root = target
    else:
        print(f"FAIL path does not exist: {target}")
        return 1

    findings: list[tuple[str, str]] = []
    checked = 0
    fixed_files = 0
    for source in sources:
        relative = source.relative_to(root)
        if relative.parts[0] in EXCLUDED_DIRS or relative.parts[0].startswith("."):
            continue
        has_table, rewrites = check_file(source, str(relative), tolerance, findings, fix)
        if has_table:
            checked += 1
        if rewrites:
            raw = source.read_text(encoding="utf-8").splitlines()
            for line_number, new_row in rewrites.items():
                raw[line_number - 1] = new_row
            source.write_text("\n".join(raw) + "\n", encoding="utf-8")
            fixed_files += 1
            print(f"FIXED {relative} ({len(rewrites)} row(s) re-anchored)")

    for severity, message in findings:
        print(f"{severity} {message}")
    fails = sum(1 for severity, _ in findings if severity == "FAIL")
    if fails:
        print(f"{fails} issue(s) found")
        return 1

    if fix and fixed_files:
        print("Run scripts/format-table.py on the fixed files to restore column alignment.")
    notes = len(findings) - fails
    suffix = f" ({notes} note(s))" if notes else ""
    print(f"PASS {checked} contents table(s) verified{suffix}")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
