#!/usr/bin/env python3
"""Mechanical style checker for Markdown documents produced by this skill.

Covers the scriptable items of process/document-checklist.md: structure,
spacing, characters, lists, code fences, and table structure and alignment.

Non-ASCII characters in prose (outside inline code spans) are reported as
warnings, not failures - they may be a deliberate document convention.
Letters (typically language diacritics) aggregate into a single summary
warning, while non-ASCII punctuation and symbols still report per line.
Box-drawing characters (U+2500-U+257F) are exempt.

`text`/`txt` fence tags are warnings for the same reason - an existing
document may carry them as its established convention, while new content
defaults to untagged fences for plain text.

Two block-shape classes are warnings as well: a block that opens like a
mid-sentence continuation - a lowercase or `(` start after a block lacking
sentence-final punctuation, which is how blank-line-split wrapped sentences
surface - and a sentence opening with a code span or emphasis marker, which
the English baseline asks to lead with a word instead.

Two canonical shapes are tolerated inside those classes: a heading directly
under the H1 title reads as a subtitle and is not an empty heading, and a
paragraph opening with a `**Label** - ` lead uses an established
label-aside form rather than a bare emphasis start.

An optional per-document configuration file - named by `document_config` in
this skill's `scripts/document-checks.json` - in the document's directory or
an ancestor parametrizes the run: `width` supplies a line limit, `findings` lists
issue substrings suppressed from the report, and `lazy_continuation`
declares the flush-left list dialect, switching the findings for missing
blank lines around lists and tables off. `table_pipe_escape` selects the
escape form written for a literal pipe inside a table code span -
`backslash` by default, `entity` for a renderer that requires `&#124;`.

Run this file in place from the skill repository -
`python <skill-root>/scripts/validate-document.py` - and run it on the
document file. Copy it under a `.tmp.` name into the working
repository's designated workspace directory (or the repository root when no designated workspace
exists) only when the skill root cannot be invoked, and remove the copy
afterward.

Usage: python validate-document.py <file.md> [--width N] [--payload-markdown]

  --width N            flag lines longer than N characters (tables excluded)
  --payload-markdown   apply a curated subset of checks inside ```markdown
                       fenced blocks (embedded payload documents): trailing
                       whitespace, consecutive blank lines, lone list
                       markers, blockquote row and separator checks, and
                       heading checks
"""

import argparse
import json
import re
import sys
from pathlib import Path

FENCE = re.compile(r"^\s*(`{3,}|~{3,})\s*(\w*)")
HEADING = re.compile(r"^(#{1,6})\s")
BULLET = re.compile(r"^\s*[-*+] ")
ORDERED = re.compile(r"^\s*\d+\. ")
BQ_LINK_ROW = re.compile(r"^>\s*(?:!?\[[^\]]*\]\([^)]*\)\s*)+$")
BQ_FIELD_ROW = re.compile(r"^>\s*\*\*[^*\n]+:\*\*|^>\s*\*\*[^*\n]+\*\*:")
BQ_SEPARATOR = re.compile(r"^\s*>\s*$")
BQ_QUOTE_LINE = re.compile(r"^\s*>")
QFENCE = re.compile(r"^\s*>\s*(`{3,}|~{3,})")
LONE_ITEM = re.compile(r"^\s*[-*+][ \t]*$")
LONE_ORDERED = re.compile(r"^\d+[.)][ \t]*$")
TYPO_QUOTES = "“”‘’‚„«»"
LABEL_LINE = re.compile(r"^\*\*[^*\n]+\*\*:?\s*$")
LABEL_LEAD = re.compile(r"^\*\*[^*\n]+\*\*\s+-\s")
DEFINITION_LINE = re.compile(r"^\*\*[^*\n]+\*\*:")
HRULE = re.compile(r"^\s*([-*_]\s*){3,}$")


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
            m = line.find("`", k)
            if m == -1:
                break
            n = m
            while n < len(line) and line[n] == "`":
                n += 1
            if n - m == run:
                close, k = m, n
                break
            k = n
        if close == -1:
            i = j
        else:
            spans.append((i, k))
            i = k
    return spans


def escaped(text, index):
    backslashes = 0
    cursor = index - 1
    while cursor >= 0 and text[cursor] == "\\":
        backslashes += 1
        cursor -= 1
    return bool(backslashes % 2)


def code_span_pipe(line):
    for start, end in code_spans(line):
        span = line[start:end]
        if any(
            span[i] == "|" and not escaped(span, i)
            for i in range(len(span))
        ):
            return span
    return None


def splits_code_span(line, following, closes_first=False):
    """True when a backtick run on `line` opens a code span that only closes
    on the next line. Legal Markdown, but a later rejoin of the two lines can
    shift every backtick after it, so it is reported as a warning.

    `closes_first` marks a line that continues a span opened on the line
    above - its first backtick run closes that span and is skipped."""
    if not following.strip() or FENCE.match(following):
        return False
    if closes_first:
        first = re.search(r"`+", line)
        if first is None:
            return False
        line = line[first.end():]
    covered = set()
    for s, e in code_spans(line):
        covered.update(range(s, e))
    i = 0
    while i < len(line):
        if line[i] == "`" and i not in covered:
            j = i
            while j < len(line) and line[j] == "`":
                j += 1
            return any(len(run) == j - i for run in re.findall(r"`+", following))
        i += 1
    return False


def strip_code(line):
    out, pos = [], 0
    for s, e in code_spans(line):
        out.append(line[pos:s])
        pos = e
    out.append(line[pos:])
    return "".join(out)


def sep_like(cells):
    stripped = [c.strip() for c in cells]
    return (
        len(stripped) > 0
        and all(set(c) <= set("-:") for c in stripped)
        and any("-" in c for c in stripped)
    )


def split_table_row(line):
    parts, cur = [], []
    for i, ch in enumerate(line):
        if ch == "|" and not escaped(line, i):
            parts.append("".join(cur))
            cur = []
        else:
            cur.append(ch)
    parts.append("".join(cur))
    if parts and parts[0] == "":
        parts = parts[1:]
    if parts and parts[-1].strip() == "":
        parts = parts[:-1]
    return parts


def parse_row(line):
    return [c.strip() for c in split_table_row(line)]


def raw_cells(line):
    return split_table_row(line)


def in_payload(fences, payload_markdown):
    return payload_markdown and bool(fences) and all(
        lang == "markdown" for _, lang, *_ in fences
    )


def check_tables(lines, issues, pipe_escape="backslash"):
    i = 0
    fences = []
    sep_styles = set()
    while i < len(lines):
        fence = FENCE.match(lines[i])
        if fence:
            marker = len(fence.group(1))
            if fences:
                if marker >= fences[-1][0] and fence.group(1)[0] == fences[-1][2]:
                    fences.pop()
            else:
                fences.append((marker, fence.group(2), fence.group(1)[0]))
            i += 1
            continue
        if fences or not lines[i].startswith("|"):
            i += 1
            continue
        block = []
        start = i
        while i < len(lines) and lines[i].startswith("|"):
            block.append(lines[i])
            i += 1
        rows = [raw_cells(l) for l in block]
        ncols = max(len(r) for r in rows)

        for offset, line in enumerate(block):
            if line.startswith("||"):
                issues.append(
                    f"line {start + offset + 1}: row starts with a double pipe"
                )
            piped = code_span_pipe(line)
            if piped is not None:
                repair = "&#124;" if pipe_escape == "entity" else "\\|"
                issues.append(
                    f"line {start + offset + 1}: literal pipe inside "
                    f"code span {piped[:40]} splits the table cell "
                    f"- escape it as `{repair}`")

        sep_idx = next((k for k, r in enumerate(rows) if sep_like(r)), None)
        if sep_idx is None:
            issues.append(f"line {start + 1}: table has no separator row")
        else:
            if sep_idx != 1:
                issues.append(
                    f"line {start + sep_idx + 1}: separator row is not the "
                    "second table row"
                )
            missing = [
                str(j + 1) for j, c in enumerate(rows[sep_idx]) if "-" not in c
            ]
            if missing:
                issues.append(
                    f"line {start + sep_idx + 1}: separator cell(s) "
                    + ", ".join(missing) + " lack(s) hyphens"
                )

        for j in range(ncols):
            if all(
                j >= len(r) or r[j].strip() == ""
                for r in rows
                if not sep_like(r)
            ):
                issues.append(
                    f"line {start + 1}: column {j + 1} is empty in every row"
                )

        widths = [0] * ncols
        for r in rows:
            if sep_like(r):
                for c in r:
                    if "-" in c:
                        sep_styles.add(
                            "spaced" if c != c.strip() else "compact"
                        )
                continue
            for j in range(ncols):
                cell = r[j].strip() if j < len(r) else ""
                widths[j] = max(widths[j], len(cell))
        for offset, r in enumerate(rows):
            if len(r) != ncols:
                issues.append(f"line {start + offset + 1}: ragged table row")
                continue
            if sep_like(r):
                for j, cell in enumerate(r):
                    if len(cell) != widths[j] + 2:
                        issues.append(
                            f"line {start + offset + 1}: separator cell width mismatch"
                        )
                        break
                continue
            for j, cell in enumerate(r):
                if len(cell) != widths[j] + 2:
                    issues.append(
                        f"line {start + offset + 1}: table cell not padded to column width"
                    )
                    break
    if len(sep_styles) > 1:
        issues.append("document mixes spaced and compact table separators")


def load_checks():
    """Read scripts/document-checks.json beside this script - the skill's
    declaration of its document configuration file and repair tool. A missing
    or invalid file declares nothing."""
    probe = Path(__file__).resolve().parent / "document-checks.json"
    try:
        data = json.loads(probe.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return {}
    return data if isinstance(data, dict) else {}


def load_config(path):
    """Find the declared document configuration file in the document's
    directory or an ancestor - none is searched when the skill declares none.

    Returns (config dict, config path or None). Keys are single English
    words; the format is draft: ``width`` overrides a missing --width,
    ``findings`` lists issue substrings suppressed from the FAIL report,
    and ``lazy_continuation`` declares the flush-left dialect in which a
    column-0 line may continue a list item - the findings for missing
    blank lines around lists and tables switch off.
    """
    name = load_checks().get("document_config")
    if not isinstance(name, str) or not name:
        return {}, None
    directory = Path(path).resolve().parent
    for candidate in (directory, *directory.parents):
        cfg = candidate / name
        if cfg.is_file():
            try:
                data = json.loads(cfg.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return {}, cfg
            return (data if isinstance(data, dict) else {}), cfg
    return {}, None


def main(path, width, payload_markdown):
    config, config_path = load_config(path)
    if not width and isinstance(config.get("width"), int):
        width = config["width"]
    suppress = config.get("findings")
    suppress = suppress if isinstance(suppress, list) else []
    lazy = bool(config.get("lazy_continuation"))
    raw = open(path, "rb").read()
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        print(f"FAIL {path}: not decodable as UTF-8, check encoding first "
              "(see conventions/file-encoding.md)")
        return 1

    lines = text.replace("\r\n", "\n").split("\n")
    issues = []
    warnings = []
    foreign_letters = {}
    split_carry = -1    # index of a line that closes a span opened on the line above

    h1 = 0
    h1_heads: list[str] = []
    fences = []
    fence_first = -1
    in_indented = False
    last_open_heading = -1
    last_open_level = 0
    prev_open_level = 0
    prev = ""
    prev_text = ""
    qfence = None
    for i, line in enumerate(lines):
        n = i + 1
        fence = FENCE.match(line)
        if fence:
            marker = len(fence.group(1))
            if fences:
                if marker >= fences[-1][0] and fence.group(1)[0] == fences[-1][2]:
                    if i > fence_first + 1 and lines[i - 1].strip() == "":
                        issues.append(f"line {n}: blank line at end of code block")
                    if i + 1 < len(lines) and lines[i + 1].strip() != "":
                        issues.append(f"line {n}: no blank line after code block")
                    fences.pop()
            else:
                if prev.strip() != "" and not HEADING.match(prev):
                    issues.append(f"line {n}: no blank line before code block")
                if fence.group(2) in ("text", "txt"):
                    warnings.append(
                        f"line {n}: '{fence.group(2)}' tag on fenced block - "
                        "plain-text blocks default to untagged fences in new content"
                    )
                fence_first = i
                fences.append((marker, fence.group(2), fence.group(1)[0]))
            prev = line
            continue

        if line != line.rstrip(" \t"):
            issues.append(f"line {n}: trailing whitespace")

        if fences and not in_payload(fences, payload_markdown):
            if i == fence_first + 1 and line.strip() == "":
                issues.append(f"line {n}: blank line at start of code block")
            prev = line
            continue

        payload = in_payload(fences, payload_markdown)
        indent = len(line) - len(line.lstrip())
        indented_code = indent >= 4 and (
            payload
            or (
                not (BULLET.match(line) or ORDERED.match(line))
                and (in_indented or prev.strip() == "")
            )
        )
        if indented_code:
            in_indented = True
        elif line.strip():
            in_indented = False

        if line.strip() == "" and prev.strip() == "":
            issues.append(f"line {n}: consecutive blank lines")

        if LONE_ITEM.match(line) or LONE_ORDERED.match(line):
            issues.append(f"line {n}: lone list marker")

        heading = HEADING.match(line)
        if heading:
            level = len(heading.group(1))
            if (
                    last_open_heading >= 0
                    and level <= last_open_level
                    and prev_open_level != 1
                    and all(
                        lines[j].strip() == ""
                        for j in range(last_open_heading + 1, i))):
                warnings.append(
                    f"line {last_open_heading + 1}: empty heading")
            prev_open_level = last_open_level
            last_open_heading = i
            last_open_level = level
            if not payload:
                if level == 1:
                    h1 += 1
                    h1_heads.append(line.lstrip("#").strip())
                if level >= 4:
                    issues.append(f"line {n}: heading deeper than H3")
                if line.rstrip().endswith((".", ",", ":", ";", "!", "?")):
                    issues.append(f"line {n}: heading ends with punctuation")

        if not payload and not indented_code:
            prose = strip_code(line)
            if any(q in prose for q in TYPO_QUOTES):
                issues.append(f"line {n}: typographic quote or apostrophe")

            if re.search(r"(?<!\w);|;(?!\w)", prose) and not line.startswith("|"):
                issues.append(f"line {n}: semicolon in prose")

            split_open = splits_code_span(line, lines[i + 1] if i + 1 < len(lines) else "",
                                          closes_first=split_carry == i)
            if split_open:
                split_carry = i + 1
                warnings.append(f"line {n}: code span continues onto the next line - "
                                "join the lines so a later rejoin cannot shift its backticks")

            if re.search(r"(?<![\w*])\*\* \S[^*]*\S \*\*(?!\w)", line):
                issues.append(f"line {n}: spaced bold markers render literally")

            if not line.lstrip().startswith("|") \
                    and line.rstrip().endswith("|"):
                issues.append(
                    f"line {n}: stranded table fragment - "
                    "line ends with a bare pipe")

            if re.search(r"[\U0001F300-\U0001FAFF☀-➿⬀-⯿]", prose):
                issues.append(f"line {n}: emoji or pictograph")

            prev_heading = HEADING.match(prev)
            if prev_heading and not heading and line.strip() != "":
                issues.append(f"line {n - 1}: no blank line after heading")
            if (
                heading
                and prev.strip() != ""
                and not prev_heading
                and prev.strip() not in ("---", "+++")
            ):
                issues.append(f"line {n}: no blank line before heading")

            foreign = [
                c for c in dict.fromkeys(prose)
                if ord(c) > 127
                and not 0x2500 <= ord(c) <= 0x257F  # box-drawing
                and not 0x2190 <= ord(c) <= 0x21FF  # arrows
            ]
            symbols = [c for c in foreign if not c.isalpha()]
            if symbols:
                warnings.append(
                    f"line {n}: non-ASCII character(s) in prose: "
                    + " ".join(f"U+{ord(c):04X} '{c}'" for c in symbols)
                )
            for c in foreign:
                if c.isalpha():
                    foreign_letters[c] = foreign_letters.get(c, 0) + 1

        if width and not line.startswith("|") and not indented_code \
                and len(line) > width:
            issues.append(f"line {n}: {len(line)} chars exceeds width {width}")

        if indented_code:
            prev = line
            continue

        structural = BULLET.match(line) or ORDERED.match(line) or line.startswith("|")
        prev_structural = BULLET.match(prev) or ORDERED.match(prev) or prev.startswith("|")
        continuation = line[:1] in (" ", "\t") and line.strip() != ""
        prev_continuation = prev[:1] in (" ", "\t") and prev.strip() != ""
        if (
            structural
            and not payload
            and prev.strip() != ""
            and not prev_structural
            and not prev_continuation
            and not lazy
        ):
            issues.append(f"line {n}: no blank line before list or table")
        if (
            prev_structural
            and not structural
            and not payload
            and not continuation
            and line.strip() != ""
            and not lazy
        ):
            issues.append(f"line {n}: no blank line after list or table")

        qf = QFENCE.match(line)
        if qfence is None:
            if qf:
                qfence = (len(qf.group(1)), qf.group(1)[0])
        elif qf and len(qf.group(1)) >= qfence[0] \
                and qf.group(1)[0] == qfence[1]:
            qfence = None

        if qfence is None:
            if (BQ_SEPARATOR.match(line)
                    and i > 0 and BQ_QUOTE_LINE.match(lines[i - 1])
                    and i + 1 < len(lines)
                    and BQ_QUOTE_LINE.match(lines[i + 1])):
                issues.append(
                    f"line {n}: blockquote separator row joins quote "
                    "paragraphs - split into separate blockquote blocks")

            if (BQ_LINK_ROW.match(line)
                    and prev.startswith(">")
                    and prev.lstrip("> ").strip() != ""):
                issues.append(
                    f"line {n}: blockquote link row merges into the previous "
                    "paragraph - split into a separate blockquote block")

            if (BQ_FIELD_ROW.match(line)
                    and prev.startswith(">")
                    and prev.lstrip("> ").strip() != ""):
                issues.append(
                    f"line {n}: blockquote field row merges into the previous "
                    "paragraph - split into a separate blockquote block")

        if (
            not payload
            and line.strip() != ""
            and prev.strip() == ""
            and prev_text.strip() != ""
        ):
            opener = line.lstrip()
            probe = opener.lstrip("`*_ ")
            aside_split = (
                opener.startswith("- ")
                and not (BULLET.match(prev_text) or ORDERED.match(prev_text))
                and not LABEL_LINE.match(prev_text.strip())
                and opener[2:].lstrip("`*_ ")[:1].islower()
            )
            if not prev_text.rstrip().endswith((".", "!", "?", ":")):
                if opener.startswith("(") or probe[:1].islower() or aside_split:
                    warnings.append(
                        f"line {n}: block opens like a mid-sentence "
                        "continuation - a blank line may split a wrapped "
                        "sentence")
            if (
                not HRULE.match(opener)
                and not LABEL_LINE.match(opener)
                and not LABEL_LEAD.match(opener)
                and not DEFINITION_LINE.match(opener)
                and (
                    opener.startswith("`")
                    or opener[:2] in ("**", "__")
                    or opener[:1] in ("*", "_")
                )
            ):
                warnings.append(
                    f"line {n}: sentence opens with a code span or "
                    "emphasis marker - lead with a word")

        if line.strip() and not heading and not line.startswith("|"):
            prev_text = line
        prev = line

    if (
            last_open_heading >= 0
            and prev_open_level != 1
            and all(
                line.strip() == ""
                for line in lines[last_open_heading + 1:])):
        warnings.append(f"line {last_open_heading + 1}: empty heading")

    if foreign_letters:
        warnings.append(
            "non-ASCII letter(s) in prose (often diacritics - expected for "
            "non-English documents): "
            + " ".join(f"U+{ord(c):04X} '{c}'" for c in foreign_letters)
        )

    if h1 == 0:
        warnings.append("document has no H1 title (allowed for notes, verify the type)")
    if h1 > 1:
        chapter_numbers = []
        for text in h1_heads[1:]:
            match = re.match(r"^(\d+)[\s.:]", text)
            if match:
                chapter_numbers.append(int(match.group(1)))
        if len(chapter_numbers) == h1 - 1:
            if chapter_numbers != sorted(set(chapter_numbers)):
                warnings.append(
                    "numbered-chapter dialect: H1 chapter numbers are not strictly increasing"
                )
        else:
            warnings.append(f"document has {h1} H1 headings (verify numbered-chapter dialect)")

    check_tables(lines, issues, config.get("table_pipe_escape", "backslash"))

    if suppress:
        kept = []
        dropped = 0
        for message in issues:
            if any(str(entry) in message for entry in suppress):
                dropped += 1
            else:
                kept.append(message)
        issues = kept
        if dropped:
            print(f"note: {dropped} finding(s) suppressed by {config_path}")

    for message in warnings:
        print(f"WARN {path}:{message}")
    if issues:
        for message in issues:
            print(f"FAIL {path}:{message}")
        print(f"{len(issues)} issue(s) found")
        mechanical = ("semicolon in prose", "spaced bold markers", "literal pipe inside code span",
                      "no blank line")
        fixer = load_checks().get("fixer")
        if (isinstance(fixer, str) and (Path(__file__).resolve().parent / fixer).is_file()
                and any(k in m for m in issues for k in mechanical)):
            print(f"note: {path} - {fixer} repairs the mechanical "
                  "finding classes")
        return 1
    print(f"PASS {path}")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    parser = argparse.ArgumentParser(
        description="Mechanical style checker for Markdown documents."
    )
    parser.add_argument("file")
    parser.add_argument("--width", type=int, default=0,
                        help="flag lines longer than N characters")
    parser.add_argument("--payload-markdown", action="store_true",
                        help="apply curated checks inside ```markdown blocks")
    parsed = parser.parse_args()
    raise SystemExit(main(parsed.file, parsed.width, parsed.payload_markdown))
