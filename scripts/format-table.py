#!/usr/bin/env python3
"""Format Markdown tables with source-width alignment.

The formatter preserves escaped literal pipes (``a\\|b``) and Markdown
alignment markers. A table carrying an unescaped pipe inside a code span is
left unchanged because GFM reads that pipe as a cell delimiter and the row's
intended structure cannot be trusted. A pipe between two separate code spans
remains a table delimiter. Ragged rows are diagnosed and padded only after
the warning, never silently masked. Rows with an unclosed code span are left
unchanged because their pipe structure cannot be trusted.

Usage: python format-table.py <document.md> [--check] [--payload-markdown]
                                     [--drop-empty-columns]

  --check              report tables that would be reformatted and exit 1,
                       without writing the file
  --payload-markdown   also format tables inside ```markdown fenced blocks
  --drop-empty-columns remove columns empty in every non-separator row
  --spaced-separator   emit spaced separators `| --- |` instead of `|---|`
  --exclude NAME       skip path components in directory mode (repeatable)

Separator rows are normalized on every run while their `:` alignment markers
are preserved. The public ``format_text`` API returns
``(lines, warnings, table_count)`` for tests and embedding tools.
"""

import argparse
import os
import re
import sys

FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*(\w*)")


def decode(raw):
    if raw.startswith(b"\xff\xfe") or raw.startswith(b"\xfe\xff"):
        return raw.decode("utf-16"), "utf-16"
    return raw.decode("utf-8"), "utf-8"


def escaped(line, index):
    backslashes = 0
    cursor = index - 1
    while cursor >= 0 and line[cursor] == "\\":
        backslashes += 1
        cursor -= 1
    return bool(backslashes % 2)


def code_spans(line):
    spans = []
    i = 0
    while i < len(line):
        if line[i] != "`":
            i += 1
            continue
        j = i
        while j < len(line) and line[j] == "`":
            j += 1
        run = j - i
        k, close = j, -1
        while k < len(line):
            found = line.find("`", k)
            if found == -1:
                break
            end = found
            while end < len(line) and line[end] == "`":
                end += 1
            if end - found == run:
                close, k = found, end
                break
            k = end
        if close == -1:
            i = j
        else:
            spans.append((i, k))
            i = k
    return spans


def has_literal_pipe(line):
    return any(
        line[pos] == "|" and not escaped(line, pos)
        for start, end in code_spans(line)
        for pos in range(start, end)
    )


def parse_row(line):
    """Split on unescaped pipes outside backtick spans.

    Returns ``(cells, unclosed_code_span)``. Cell content keeps every source
    character, including backticks, escapes, and literal pipes.
    """
    cells, cur = [], []
    i = 1 if line.startswith("|") else 0
    n = len(line)
    unclosed = False
    while i < n:
        ch = line[i]
        if ch == "`":
            j = i
            while j < n and line[j] == "`":
                j += 1
            ticks = line[i:j]
            end = line.find(ticks, j)
            if end != -1:
                cur.append(line[i:end + len(ticks)])
                i = end + len(ticks)
                continue
            cur.append(line[i:])
            unclosed = True
            i = n
            continue
        if ch == "|" and not escaped(line, i):
            cells.append("".join(cur).strip())
            cur = []
            i += 1
            continue
        cur.append(ch)
        i += 1
    tail = "".join(cur).strip()
    if tail:
        cells.append(tail)
    return cells, unclosed


def is_sep(cells):
    return len(cells) > 0 and all(set(c) <= set("-:") and "-" in c for c in cells)


def sep_like(cells):
    return (
        len(cells) > 0
        and all(set(c) <= set("-:") for c in cells)
        and any("-" in c for c in cells)
    )


def format_block(block, start, drop_empty, spaced_sep=False):
    warnings = []
    if any(has_literal_pipe(line) for line in block):
        return block, [
            f"line {start + 1}: literal pipe in table - left unchanged"
        ], True
    parsed = [parse_row(line) for line in block]
    if any(unclosed for _, unclosed in parsed):
        return block, [
            f"line {start + 1}: unclosed code span in table - left unchanged"
        ], True
    rows = [cells for cells, _ in parsed]
    for k, line in enumerate(block):
        if line.startswith("||"):
            warnings.append(
                f"line {start + k + 1}: row starts with '||' - "
                "double pipe parses as an empty first cell"
            )
    for k, r in enumerate(rows):
        if sep_like(r) and not is_sep(r):
            warnings.append(
                f"line {start + k + 1}: separator row cell(s) lacked hyphens - normalized"
            )
        if sep_like(r) and re.search(r"\|\s+-+|-+\s+\|", block[k]):
            warnings.append(
                f"line {start + k + 1}: separator cell(s) carried spaces - normalized"
            )
        if sep_like(r):
            continue
        for c in r:
            if len(c) > 300:
                warnings.append(
                    f"line {start + k + 1}: cell exceeds the 300-character width budget ({len(c)})"
                )
                break
    ncols = max(len(r) for r in rows)
    for k, r in enumerate(rows):
        if len(r) < ncols:
            warnings.append(
                f"line {start + k + 1}: ragged row has {len(r)} cell(s), "
                f"table widest row has {ncols} - padded empty cell(s) for alignment"
            )
    rows = [r + [""] * (ncols - len(r)) for r in rows]
    empty = [
        j for j in range(ncols)
        if all(r[j] == "" for r in rows if not sep_like(r))
    ]
    if empty:
        cols = ", ".join(str(j + 1) for j in empty)
        if drop_empty and len(empty) < ncols:
            drop = set(empty)
            rows = [[c for j, c in enumerate(r) if j not in drop] for r in rows]
            ncols -= len(empty)
            warnings.append(f"line {start + 1}: dropped empty column(s) {cols}")
        elif drop_empty:
            warnings.append(f"line {start + 1}: every column is empty - table left unchanged")
        else:
            warnings.append(
                f"line {start + 1}: column(s) {cols} empty in every row "
                "(use --drop-empty-columns to remove)"
            )
    widths = [1] * ncols
    for r in rows:
        if sep_like(r):
            continue
        for j, c in enumerate(r):
            widths[j] = max(widths[j], len(c))
    out = []
    for r in rows:
        if sep_like(r):
            separators = []
            for cell, width in zip(r, widths):
                left = ":" if cell.startswith(":") else ""
                right = ":" if cell.endswith(":") else ""
                size = width if spaced_sep else width + 2
                separators.append(
                    left + "-" * max(1, size - len(left) - len(right)) + right
                )
            if spaced_sep:
                out.append("| " + " | ".join(separators) + " |")
            else:
                out.append("|" + "|".join(separators) + "|")
        else:
            out.append(
                "| " + " | ".join(c.ljust(widths[j]) for j, c in enumerate(r)) + " |"
            )
    return out, warnings, False


def in_payload(fences, payload_markdown):
    return payload_markdown and bool(fences) and all(
        lang == "markdown" for _, lang, *_ in fences
    )


def format_text(raw, drop_empty=False, payload_markdown=False, spaced_sep=False):
    """Format one document's text; returns (lines, warnings, table_count)."""
    lines = raw.replace("\r\n", "\n").split("\n")
    out, i, tables, all_warnings = [], 0, 0, []
    fences = []
    skipped_tables = []
    while i < len(lines):
        line = lines[i]
        fence = FENCE.match(line)
        if fence:
            marker = len(fence.group(1))
            if fences:
                if marker >= fences[-1][0] and fence.group(1)[0] == fences[-1][2]:
                    fences.pop()
                elif fences[-1][1] == "markdown":
                    fences.append((marker, fence.group(2), fence.group(1)[0]))
            else:
                fences.append((marker, fence.group(2), fence.group(1)[0]))
            out.append(line)
            i += 1
            continue
        if (not fences or in_payload(fences, payload_markdown)) and line.startswith("|"):
            block = []
            start = i
            while i < len(lines) and lines[i].startswith("|"):
                block.append(lines[i])
                i += 1
            formatted, warnings, skipped = format_block(
                block, start, drop_empty, spaced_sep
            )
            all_warnings.extend(warnings)
            if skipped:
                skipped_tables.append(start + 1)
            out.extend(formatted)
            tables += 1
        else:
            out.append(line)
            i += 1
    if skipped_tables:
        all_warnings.extend(
            f"line {n}: table skipped - resolve the table structure warning before aligning"
            for n in skipped_tables
        )
    return out, all_warnings, tables


def main(path, check_only, payload_markdown, drop_empty, excludes=None, spaced_sep=False,
         prefix=""):
    """Format or check one file, or every *.md under a directory.

    Directory mode prefixes each file's findings with its path, so a
    `line N` finding names the file it belongs to. Single-file output
    keeps its bare form.
    """
    if os.path.isdir(path):
        from pathlib import Path
        files = [str(p) for p in sorted(Path(path).rglob("*.md"))
                 if not (({"work", ".git"} | set(excludes or ())) & set(p.parts))]
        if not files:
            print(f"PASS {path}: no markdown files")
            return 0
        worst = 0
        for f in files:
            worst = max(worst, main(f, check_only, payload_markdown,
                                    drop_empty, excludes, spaced_sep,
                                    prefix=f"{f}: "))
        return worst
    raw = open(path, "rb").read()
    crlf = b"\r\n" in raw
    try:
        text, encoding = decode(raw)
    except UnicodeDecodeError:
        print(f"FAIL {path}: not decodable as UTF-8 or UTF-16 - check encoding first")
        return 1
    lines = text.replace("\r\n", "\n").split("\n")
    out, warnings, tables = format_text(
        text, drop_empty, payload_markdown, spaced_sep
    )
    for message in warnings:
        print(f"{prefix}{message}")
    changed = [i + 1 for i, pair in enumerate(zip(lines, out)) if pair[0] != pair[1]]

    if check_only:
        for n in changed:
            print(f"{prefix}line {n}: table would be reformatted")
        skipped = sum(1 for message in warnings if "table skipped" in message)
        if changed or skipped:
            print(f"{prefix}{len(changed)} table(s) need formatting, {skipped} skipped")
            return 1
        print(f"PASS {path}: {tables} table(s) already aligned")
        return 0

    eol = "\r\n" if crlf else "\n"
    tmp = path + ".tmp-write"
    try:
        with open(tmp, "wb") as handle:
            handle.write(eol.join(out).encode(encoding))
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)
    if crlf:
        print(f"{prefix}note: file uses CRLF line endings - preserved")
    print(f"{prefix}formatted {tables} tables")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(
        description="Format Markdown tables with source-width alignment."
    )
    parser.add_argument("file")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--exclude", action="append", default=[], metavar="NAME",
                        help="skip this path component in directory mode (repeatable)")
    parser.add_argument("--payload-markdown", action="store_true")
    parser.add_argument("--drop-empty-columns", action="store_true",
                        help="remove columns empty in every non-separator row")
    parser.add_argument("--spaced-separator", action="store_true",
                        help="emit spaced separators | --- | instead of compact |---|")
    parsed = parser.parse_args()
    raise SystemExit(main(parsed.file, parsed.check, parsed.payload_markdown,
                          parsed.drop_empty_columns, parsed.exclude,
                          parsed.spaced_separator))
