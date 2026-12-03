#!/usr/bin/env python3
"""Optimize the Markdown documents of a skill or collection - staged, agent-driven.

The tool owns the deterministic half of document optimization: discovery,
classification, measurement, staging, protected-span extraction, candidate
validation, atomic application, and final verification. The semantic half -
rewriting prose without changing behavior - belongs to the host agent, which
reads a generated brief per document and writes a candidate and a trace file
into the stage. No model API is called and no content leaves the machine,
except through an explicitly configured local --token-counter command.

Subcommands:
  scan    <target>              inventory, classify, and measure (read-only)
  plan    <target> [--stage D]  stage originals, briefs, and the processing queue
  propose <stage>               report detected opportunities and how to fix them
  mark    <stage> <rel> ...     record a reviewed document's decision as a trace
  check   <stage>               validate candidates against originals (read-only)
  apply   <stage> [--write]     dry-run by default, --write replaces validated files
  restore <stage> [--write]     return applied files to their staged originals
  verify  <stage> [--report P]  rescan, assign final statuses, write the report

Stage layout:
  manifest.json            run inputs, per-document baseline, hashes, encoding
  queue.md                 prioritized processing queue for the agent
  original/<rel>           byte copies of every candidate document
  brief/<rel>.brief.md     per-document handoff for the agent
  candidate/<rel>          agent-written candidate document
  trace/<rel>.json         agent-written decision and requirement trace
  check.json, apply.json, verify.json, report.md

Exit statuses: 0 = completed with no failure, 1 = findings, rejections,
pending documents, or failed writes, 2 = usage error.
"""

from __future__ import annotations

import argparse
import datetime as dt
import fnmatch
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

TOOL_VERSION = 1
SCRIPT_DIR = Path(__file__).resolve().parent
FORMAT_TABLE = SCRIPT_DIR / "format-table.py"
MARKDOWN_SUFFIXES = {".md", ".markdown"}
PRUNED_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", ".tox",
               ".pytest_cache", ".mypy_cache", "work"}

PROTECTED_CLASSES = {"license", "history", "fixture", "template", "example",
                     "generated", "human-overview", "governance-human",
                     "report", "translation"}
QUEUE_PRIORITY = ["skill-router", "agent-instructions", "skill-entry",
                  "procedure", "governance", "resource-index", "reference",
                  "language-rules", "document", "other"]
DECISION_STATUSES = {"optimized", "unchanged", "partial", "blocked"}
NORMATIVE_WORDS = ["must", "never", "only", "unless", "except", "all", "each",
                   "every", "any", "before", "after", "until", "always",
                   "should", "may", "required", "not", "no", "without", "or",
                   "and"]
STRONG_WORDS = {"must", "never", "only", "unless", "except", "until",
                "always", "required", "not", "no", "without"}

FENCE_RE = re.compile(r"^(\s*)(`{3,}|~{3,})")
HEADING_RE = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
LIST_RE = re.compile(r"^\s*(?:[-*+]|\d+[.)])\s+")
QUOTE_RE = re.compile(r"^\s*>")
CODE_SPAN_RE = re.compile(r"(`+)(.+?)\1")
LINK_RE = re.compile(r"\[[^\]\n]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
REFDEF_RE = re.compile(r"^\s{0,3}\[[^\]]+\]:\s*<?(\S+?)>?(?:\s|$)")
URL_RE = re.compile(r"https?://[^\s)>\]\"'`]+")
COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
NUMBER_RE = re.compile(r"(?<![\w.])\d+(?:\.\d+)*(?![\w])")
QUOTED_RE = re.compile(r"\"([^\"\n]{1,160})\"")
WORD_RE = re.compile(r"\b(" + "|".join(NORMATIVE_WORDS) + r")\b|n't\b",
                     re.I)
SENTENCE_JOIN_RE = re.compile(r"[a-z0-9)\]\"'][.!?]\s+[A-Z]")


# ---------------------------------------------------------------- utilities

def die(message: str) -> int:
    print(f"ERROR {message}", file=sys.stderr)
    return 2


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def now_stamp() -> str:
    return dt.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")


def read_json(path: Path) -> dict:
    with open(path, "r", encoding="utf-8", newline="") as handle:
        return json.load(handle)


def write_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        json.dump(data, handle, indent=2, ensure_ascii=False)
        handle.write("\n")


def write_text(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def decode(data: bytes) -> dict:
    """Describe encoding, BOM, line endings, and final newline of raw bytes."""
    bom = data.startswith(b"\xef\xbb\xbf")
    body = data[3:] if bom else data
    try:
        text = body.decode("utf-8")
    except UnicodeDecodeError:
        return {"utf8": False, "bom": bom, "eol": "unknown",
                "final_newline": data.endswith(b"\n"), "text": None}
    crlf = text.count("\r\n")
    lf = text.count("\n") - crlf
    lone_cr = text.count("\r") - crlf
    if lone_cr:
        eol = "mixed"
    elif crlf and lf:
        eol = "mixed"
    elif crlf:
        eol = "crlf"
    elif lf:
        eol = "lf"
    else:
        eol = "none"
    normalized = text.replace("\r\n", "\n")
    return {"utf8": True, "bom": bom, "eol": eol,
            "final_newline": normalized.endswith("\n"), "text": normalized}


def encode_like(text: str, enc: dict) -> bytes:
    """Re-encode normalized text with the original BOM, EOL, final newline."""
    body = text.rstrip("\n") if not enc["final_newline"] else text
    if enc["final_newline"] and not body.endswith("\n"):
        body += "\n"
    if enc["eol"] == "crlf":
        body = body.replace("\n", "\r\n")
    raw = body.encode("utf-8")
    return (b"\xef\xbb\xbf" + raw) if enc["bom"] else raw


def measure(text: str, counter: dict | None) -> dict:
    lines = text.split("\n")
    if lines and lines[-1] == "":
        lines = lines[:-1]
    result = {
        "bytes": len(text.encode("utf-8")),
        "chars": len(text),
        "lines": len(lines),
        "logical_lines": sum(1 for line in lines if line.strip()),
        "words": len(text.split()),
        "tokens": None,
        "tokenizer": None,
        "token_estimate": round(len(text) / 4),
        "token_estimate_method": "chars/4 heuristic, not a token count",
    }
    if counter:
        count = run_token_counter(counter, text)
        if count is not None:
            result["tokens"] = count
            result["tokenizer"] = counter["name"]
    return result


def run_token_counter(counter: dict, text: str) -> int | None:
    try:
        proc = subprocess.run(counter["argv"], input=text, capture_output=True,
                              encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.SubprocessError):
        return None
    match = re.search(r"\d+", proc.stdout or "")
    return int(match.group(0)) if proc.returncode == 0 and match else None


def make_counter(command: str | None, name: str | None) -> dict | None:
    if not command:
        return None
    argv = shlex.split(command, posix=os.name != "nt")
    return {"command": command, "argv": argv,
            "name": name or "unnamed tokenizer (version not declared)"}


def md_table(headers: list[str], rows: list[list[str]]) -> str:
    cells = [headers] + [[str(cell) for cell in row] for row in rows]
    widths = [max(len(row[index]) for row in cells)
              for index in range(len(headers))]
    def render(row: list[str]) -> str:
        return "| " + " | ".join(cell.ljust(widths[index])
                                 for index, cell in enumerate(row)) + " |"
    separator = "|" + "|".join("-" * (width + 2) for width in widths) + "|"
    return "\n".join([render(headers), separator] + [render(r) for r in rows])


def signed(value: int) -> str:
    return f"+{value}" if value > 0 else str(value)


# ----------------------------------------------------------------- analysis

def strip_code(line: str) -> str:
    return CODE_SPAN_RE.sub(" ", line)


def split_row(line: str) -> list[str]:
    """Split a Markdown table row on unescaped pipes outside code spans."""
    cells, current, index, tick = [], [], 0, 0
    text = line.strip()
    while index < len(text):
        char = text[index]
        if char == "\\" and index + 1 < len(text):
            current.append(text[index:index + 2])
            index += 2
            continue
        if char == "`":
            run = len(text[index:]) - len(text[index:].lstrip("`"))
            if tick == 0:
                tick = run
            elif tick == run:
                tick = 0
            current.append("`" * run)
            index += run
            continue
        if char == "|" and tick == 0:
            cells.append("".join(current))
            current = []
        else:
            current.append(char)
        index += 1
    cells.append("".join(current))
    if cells and cells[0].strip() == "":
        cells = cells[1:]
    if cells and cells[-1].strip() == "":
        cells = cells[:-1]
    return [cell.strip() for cell in cells]


def analyze(text: str) -> dict:
    """Extract protected spans and layout signals from normalized text."""
    lines = text.split("\n")
    kinds: list[str] = []
    info: dict = {"frontmatter": None, "fences": [], "comments": [],
                  "code_spans": [], "links": [], "urls": [], "headings": [],
                  "numbers": [], "quotes": [], "keywords": {}, "tables": [],
                  "continuations": 0, "list_continuations": 0,
                  "joined_sentences": 0, "semicolons": 0,
                  "trailing_whitespace": 0, "tabs": 0, "contents": None}
    index = 0
    if lines and lines[0].strip() == "---":
        for end in range(1, len(lines)):
            if lines[end].strip() in ("---", "..."):
                info["frontmatter"] = {"start": 1, "end": end + 1,
                                       "text": "\n".join(lines[:end + 1])}
                kinds.extend(["front"] * (end + 1))
                index = end + 1
                break
    fence: tuple[str, int, int] | None = None
    fence_lines: list[str] = []
    comment_open = False
    section = ""
    for number in range(index, len(lines)):
        line = lines[number]
        if fence:
            fence_lines.append(line)
            stripped = line.strip()
            char, size, start = fence
            if stripped and set(stripped) == {char} and len(stripped) >= size:
                info["fences"].append({"start": start, "end": number + 1,
                                       "text": "\n".join(fence_lines)})
                fence = None
            kinds.append("fence")
            continue
        match = FENCE_RE.match(line)
        if match:
            marker = match.group(2)
            fence = (marker[0], len(marker), number + 1)
            fence_lines = [line]
            kinds.append("fence")
            continue
        if comment_open:
            kinds.append("comment")
            if "-->" in line:
                comment_open = False
            continue
        if "<!--" in line and "-->" not in line.split("<!--", 1)[1]:
            comment_open = True
            kinds.append("comment")
            continue
        if line != line.rstrip():
            info["trailing_whitespace"] += 1
        if "\t" in line:
            info["tabs"] += 1
        stripped = line.strip()
        heading = HEADING_RE.match(line)
        if not stripped:
            kinds.append("blank")
        elif heading:
            kinds.append("heading")
            level = len(heading.group(1))
            info["headings"].append({"level": level,
                                     "text": heading.group(2).strip(),
                                     "line": number + 1})
            if level <= 2:
                section = heading.group(2).strip().lower()
        elif stripped.startswith("|"):
            kinds.append("table")
        elif LIST_RE.match(line):
            kinds.append("list")
        elif QUOTE_RE.match(line):
            kinds.append("quote")
        elif line[:1] in (" ", "\t") and kinds and kinds[-1] in (
                "list", "list-cont"):
            kinds.append("list-cont")
            info["list_continuations"] += 1
        else:
            kinds.append("prose")
            if kinds[-2:-1] == ["prose"]:
                info["continuations"] += 1
        if kinds[-1] in ("prose", "list", "quote", "list-cont"):
            plain = strip_code(line)
            info["semicolons"] += plain.count(";")
            info["joined_sentences"] += len(SENTENCE_JOIN_RE.findall(plain))
        if kinds[-1] != "blank":
            collect_literals(line, kinds[-1], section, info)
    if fence:
        info["fences"].append({"start": fence[2], "end": len(lines),
                               "text": "\n".join(fence_lines)})
    info["comments"] = COMMENT_RE.findall(text)
    info["tables"] = collect_tables(lines, kinds)
    info["contents"] = collect_contents(lines, kinds, info["headings"])
    return info


def collect_literals(line: str, kind: str, section: str, info: dict) -> None:
    info["code_spans"].extend(match.group(2) for match in
                              CODE_SPAN_RE.finditer(line))
    info["links"].extend(LINK_RE.findall(line))
    refdef = REFDEF_RE.match(line)
    if refdef:
        info["links"].append(refdef.group(1))
    info["urls"].extend(URL_RE.findall(line))
    plain = strip_code(LINK_RE.sub(" ", URL_RE.sub(" ", line)))
    plain = COMMENT_RE.sub(" ", plain)
    if not (kind == "table" and section == "contents"):
        if kind in ("list", "list-cont"):
            plain = LIST_RE.sub(" ", plain, count=1)
        info["numbers"].extend(NUMBER_RE.findall(plain))
    info["quotes"].extend(QUOTED_RE.findall(plain))
    for match in WORD_RE.finditer(plain):
        word = (match.group(1) or "not").lower()
        info["keywords"][word] = info["keywords"].get(word, 0) + 1


def collect_tables(lines: list[str], kinds: list[str]) -> list[dict]:
    tables, block = [], []
    for number, kind in enumerate(kinds + ["end"]):
        if kind == "table":
            block.append(number)
            continue
        if block:
            rows = [lines[item] for item in block]
            widths = {len(row.rstrip()) for row in rows}
            tables.append({"start": block[0] + 1,
                           "columns": len(split_row(rows[0])),
                           "aligned": len(widths) == 1})
            block = []
    return tables


def collect_contents(lines: list[str], kinds: list[str],
                     headings: list[dict]) -> list[dict] | None:
    start = next((item["line"] for item in headings
                  if item["level"] == 2 and item["text"].lower() == "contents"),
                 None)
    if start is None:
        return None
    rows: list[list[str]] = []
    for number in range(start, len(lines)):
        if kinds[number] == "heading":
            break
        if kinds[number] == "table":
            rows.append(split_row(lines[number]))
        elif rows:
            break
    if len(rows) < 3:
        return None
    header = [cell.lower() for cell in rows[0]]
    if "line" not in header:
        return None
    line_col = header.index("line")
    anchors = []
    for row in rows[2:]:
        if len(row) > line_col and row[line_col].strip().isdigit():
            anchors.append({"name": row[0].strip(),
                            "line": int(row[line_col].strip())})
    return anchors


def anchor_drift(anchors: list[dict] | None,
                 headings: list[dict]) -> dict[str, int | None]:
    drift: dict[str, int | None] = {}
    for anchor in anchors or []:
        actual = next((item["line"] for item in headings
                       if item["text"] == anchor["name"]), None)
        drift[anchor["name"]] = (None if actual is None
                                 else abs(actual - anchor["line"]))
    return drift


# ---------------------------------------------------------------- discovery

def git_root(path: Path) -> Path | None:
    try:
        proc = subprocess.run(["git", "-C", str(path), "rev-parse",
                               "--show-toplevel"], capture_output=True,
                              encoding="utf-8", errors="replace", timeout=30)
    except (OSError, subprocess.SubprocessError):
        return None
    return Path(proc.stdout.strip()) if proc.returncode == 0 else None


def git_ignored(root: Path, rels: list[str]) -> set[str]:
    if not rels or git_root(root) is None:
        return set()
    try:
        proc = subprocess.run(["git", "-C", str(root), "check-ignore",
                               "--stdin"], input="\n".join(rels) + "\n",
                              capture_output=True, encoding="utf-8",
                              errors="replace", timeout=60)
    except (OSError, subprocess.SubprocessError):
        return set()
    return {line.strip().replace("\\", "/")
            for line in proc.stdout.splitlines() if line.strip()}


def is_within(path: Path, root: Path) -> bool:
    try:
        path.resolve().relative_to(root.resolve())
    except ValueError:
        return False
    return True


def classify(rel: str, root: Path, head: str, unprotect: set[str]) -> str:
    parts = [part.lower() for part in rel.split("/")]
    name = parts[-1]
    parent = (root / rel).parent
    if name.startswith(("license", "copying", "notice")):
        return "license"
    if name.startswith(("changelog", "history", "releases")) or any(
            part in ("decisions", "adr", "adrs") for part in parts[:-1]):
        return "history"
    if any(part in ("translations", "translation") for part in parts[:-1]):
        return "translation"
    if any(part in ("fixtures", "fixture", "testdata", "__snapshots__")
           for part in parts[:-1]):
        return "fixture"
    index_of_templates = name == "readme.md" and parts[-2:-1] in (
        ["templates"], ["template"])
    if (any(part in ("templates", "template") for part in parts[:-1])
            and not index_of_templates) \
            or name.endswith(".template.md"):
        return "template"
    if any(part in ("examples", "example", "samples", "assets")
           for part in parts[:-1]):
        return "example"
    if re.search(r"<!--[^>]*(generated|do not edit)", head, re.I):
        return "generated"
    if name == "skill.md":
        return "skill-router" if len(parts) == 1 else "skill-entry"
    if name in ("agents.md", "claude.md", "gemini.md",
                "copilot-instructions.md"):
        return "agent-instructions"
    if name == "readme.md":
        if len(parts) == 1 or (parent / "SKILL.md").is_file():
            return "human-overview"
        return "resource-index"
    if name in ("contributing.md", "security.md", "code_of_conduct.md",
                "support.md"):
        return "governance-human"
    if name in ("style.md", "maintenance.md", "versioning.md",
                "governance.md"):
        return "governance"
    if any(part in ("audit", "audits", "reports") for part in parts[:-1]):
        return "report"
    if any(part in ("process", "procedures", "workflows", "orchestrations")
           for part in parts[:-1]):
        return "procedure"
    if any(part.startswith(("lang", "locale")) for part in parts[:-1]):
        return "language-rules"
    if any(part in ("references", "reference", "principles", "rules",
                    "specs") for part in parts[:-1]):
        return "reference"
    if "docs" in parts[:-1]:
        return "document"
    return "other"


def discover(root: Path, includes: list[str], excludes: list[str],
             include_nested: bool, skip_paths: list[Path],
             unprotect: set[str]) -> tuple[list[dict], list[dict]]:
    docs: list[dict] = []
    excluded_dirs: list[dict] = []
    skip = [path.resolve() for path in skip_paths]
    for dirpath, dirnames, filenames in os.walk(root, followlinks=False):
        current = Path(dirpath)
        dirnames.sort()
        filenames.sort()
        kept = []
        for name in dirnames:
            child = current / name
            rel = child.relative_to(root).as_posix()
            if name in PRUNED_DIRS:
                continue
            if child.is_symlink():
                excluded_dirs.append({"path": rel, "reason": "symlink"})
                continue
            if any(child.resolve() == item for item in skip):
                excluded_dirs.append({"path": rel, "reason": "run-artifacts"})
                continue
            if (child / ".git").exists() and not include_nested:
                excluded_dirs.append({"path": rel,
                                      "reason": "nested-repository"})
                continue
            kept.append(name)
        dirnames[:] = kept
        for name in filenames:
            path = current / name
            if Path(name).suffix.lower() not in MARKDOWN_SUFFIXES:
                continue
            rel = path.relative_to(root).as_posix()
            docs.append({"path": rel, "file": path})
    rels = [doc["path"] for doc in docs]
    ignored = git_ignored(root, rels)
    result = []
    for doc in docs:
        rel, path = doc["path"], doc["file"]
        entry = {"path": rel, "classification": None, "status": "candidate",
                 "reason": ""}
        if path.is_symlink():
            entry.update(status="excluded", reason="symlink" if is_within(
                path, root) else "symlink-outside-target")
        elif rel in ignored:
            entry.update(status="excluded", reason="gitignored")
        elif includes and not any(fnmatch.fnmatch(rel, pattern)
                                  for pattern in includes):
            entry.update(status="excluded", reason="not-included")
        elif any(fnmatch.fnmatch(rel, pattern) for pattern in excludes):
            entry.update(status="excluded", reason="exclude-pattern")
        data = path.read_bytes() if entry["reason"] not in (
            "symlink", "symlink-outside-target") else b""
        enc = decode(data)
        head = (enc["text"] or "")[:600]
        entry["classification"] = classify(rel, root, head, unprotect)
        if entry["status"] == "candidate" and not enc["utf8"]:
            entry.update(status="excluded", reason="encoding-undetermined")
        if (entry["status"] == "candidate"
                and entry["classification"] in PROTECTED_CLASSES
                and entry["classification"] not in unprotect):
            entry.update(status="protected",
                         reason=f"{entry['classification']} content")
        entry["sha256"] = sha256(data)
        entry["encoding"] = {key: enc[key] for key in
                             ("utf8", "bom", "eol", "final_newline")}
        entry["mode"] = path.stat().st_mode & 0o777 if path.exists() else None
        entry["text"] = enc["text"]
        result.append(entry)
    return result, excluded_dirs


def governing_documents(root: Path) -> list[str]:
    found: list[str] = []
    top = git_root(root) or root
    current = root.resolve()
    while True:
        for name in ("AGENTS.md", "CLAUDE.md", "STYLE.md", "docs/STYLE.md",
                     "docs/MAINTENANCE.md"):
            candidate = current / name
            if candidate.is_file():
                found.append(str(candidate))
        if current == top.resolve() or current.parent == current:
            break
        current = current.parent
    return found


def link_graph(docs: list[dict]) -> dict[str, dict[str, list[str]]]:
    names = {doc["path"]: doc["path"].rsplit("/", 1)[-1] for doc in docs}
    graph = {doc["path"]: {"references": [], "referenced_by": []}
             for doc in docs}
    for doc in docs:
        text = doc.get("text") or ""
        for other, base in names.items():
            if other == doc["path"]:
                continue
            if other in text or (base != "README.md" and base in text):
                graph[doc["path"]]["references"].append(other)
                graph[other]["referenced_by"].append(doc["path"])
    return graph


# --------------------------------------------------------------- commands

def common_filters(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--include", action="append", default=[],
                        metavar="GLOB", help="only process matching paths")
    parser.add_argument("--exclude", action="append", default=[],
                        metavar="GLOB", help="skip matching paths")
    parser.add_argument("--include-nested", action="store_true",
                        help="descend into nested repositories")
    parser.add_argument("--unprotect", action="append", default=[],
                        metavar="CLASS",
                        help="treat a protected class as a candidate "
                             "(requires user authorization)")
    parser.add_argument("--token-counter", metavar="CMD",
                        help="local command reading text on stdin and "
                             "printing a token count")
    parser.add_argument("--token-counter-name", metavar="NAME",
                        help="tokenizer name and version for the report")


def resolve_target(raw: str) -> Path | None:
    path = Path(raw)
    return path.resolve() if path.is_dir() else None


def cmd_scan(args: argparse.Namespace) -> int:
    root = resolve_target(args.target)
    if root is None:
        return die(f"target is not a directory: {args.target}")
    counter = make_counter(args.token_counter, args.token_counter_name)
    docs, excluded_dirs = discover(root, args.include, args.exclude,
                                   args.include_nested, [],
                                   set(args.unprotect))
    for doc in docs:
        doc["metrics"] = measure(doc["text"], counter) if doc["text"] else None
        doc.pop("text")
    result = {"tool": "optimize-docs", "version": TOOL_VERSION,
              "target": str(root), "documents": docs,
              "excluded_dirs": excluded_dirs,
              "governing": governing_documents(root),
              "totals": totals(docs, "metrics")}
    if args.json:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(f"target={root}")
        for doc in docs:
            size = doc["metrics"]["bytes"] if doc["metrics"] else "-"
            note = f" ({doc['reason']})" if doc["reason"] else ""
            print(f"{doc['status']:<9} {doc['classification']:<18} "
                  f"bytes={size:<6} {doc['path']}{note}")
        for item in excluded_dirs:
            print(f"excluded-dir {item['path']} ({item['reason']})")
        print(summary_line(docs, result["totals"]))
    return 0 if docs else 1


def totals(docs: list[dict], key: str) -> dict:
    agg = {"documents": len(docs), "bytes": 0, "words": 0, "lines": 0,
           "logical_lines": 0, "tokens": 0, "token_estimate": 0}
    token_complete = True
    for doc in docs:
        metrics = doc.get(key)
        if not metrics:
            continue
        for field in ("bytes", "words", "lines", "logical_lines",
                      "token_estimate"):
            agg[field] += metrics[field]
        if metrics["tokens"] is None:
            token_complete = False
        else:
            agg["tokens"] += metrics["tokens"]
    if not token_complete:
        agg["tokens"] = None
    return agg


def summary_line(docs: list[dict], agg: dict) -> str:
    counts: dict[str, int] = {}
    for doc in docs:
        counts[doc["status"]] = counts.get(doc["status"], 0) + 1
    parts = " ".join(f"{key}={value}" for key, value in sorted(counts.items()))
    tokens = agg["tokens"] if agg["tokens"] is not None else "unavailable"
    return (f"SUMMARY documents={agg['documents']} {parts} "
            f"bytes={agg['bytes']} words={agg['words']} tokens={tokens}")


def default_stage() -> Path:
    today = dt.date.today()
    return (SCRIPT_DIR.parent / "work" / today.strftime("%Y-%m")
            / today.strftime("%Y-%m-%d")
            / f"optimize-docs-{dt.datetime.now().strftime('%H%M%S')}")


def cmd_plan(args: argparse.Namespace) -> int:
    root = resolve_target(args.target)
    if root is None:
        return die(f"target is not a directory: {args.target}")
    stage = Path(args.stage).resolve() if args.stage else default_stage()
    if stage.exists() and any(stage.iterdir()):
        return die(f"stage directory is not empty: {stage}")
    counter = make_counter(args.token_counter, args.token_counter_name)
    skip = [stage]
    if args.report:
        skip.append(Path(args.report).resolve().parent)
    docs, excluded_dirs = discover(root, args.include, args.exclude,
                                   args.include_nested, skip,
                                   set(args.unprotect))
    if not docs:
        return die(f"no Markdown documents under {root}")
    graph = link_graph(docs)
    governing = governing_documents(root)
    for doc in docs:
        text = doc.pop("text")
        doc["metrics"] = measure(text, counter) if text else None
        if doc["status"] != "candidate":
            continue
        for area in ("original", "candidate", "trace"):
            (stage / area / doc["path"]).parent.mkdir(parents=True,
                                                      exist_ok=True)
        shutil.copy2(root / doc["path"], stage / "original" / doc["path"])
        spans = analyze(text)
        doc["related"] = graph[doc["path"]]
        write_text(stage / "brief" / f"{doc['path']}.brief.md",
                   render_brief(root, stage, doc, spans, governing))
    manifest = {"tool": "optimize-docs", "version": TOOL_VERSION,
                "created": now_stamp(), "target": str(root),
                "stage": str(stage), "filters": {
                    "include": args.include, "exclude": args.exclude,
                    "include_nested": args.include_nested,
                    "unprotect": args.unprotect},
                "allow_protected": args.allow_protected,
                "token_counter": ({"command": counter["command"],
                                   "name": counter["name"]}
                                  if counter else None),
                "report": str(Path(args.report).resolve())
                if args.report else None,
                "governing": governing, "documents": docs,
                "excluded_dirs": excluded_dirs,
                "baseline": totals(docs, "metrics"),
                "baseline_checks": baseline_checks(stage, docs)}
    write_json(stage / "manifest.json", manifest)
    write_text(stage / "queue.md", render_queue(manifest))
    queued = sum(1 for doc in docs if doc["status"] == "candidate")
    print(f"stage={stage}")
    print(f"queue={stage / 'queue.md'}")
    print(summary_line(docs, manifest["baseline"]))
    print(f"STATUS PLANNED queued={queued}")
    return 0


def baseline_checks(stage: Path, docs: list[dict]) -> dict:
    result = {}
    for doc in docs:
        if doc["status"] != "candidate":
            continue
        result[doc["path"]] = format_table_check(stage / "original"
                                                 / doc["path"])
    return result


def format_table_check(path: Path) -> str:
    if not FORMAT_TABLE.is_file():
        return "unavailable"
    try:
        proc = subprocess.run([sys.executable, str(FORMAT_TABLE), str(path),
                               "--check"], capture_output=True,
                              encoding="utf-8", errors="replace", timeout=120)
    except (OSError, subprocess.SubprocessError):
        return "unavailable"
    return "pass" if proc.returncode == 0 else "fail"


OBJECTIVE = """Write the shortest clear version of this document that keeps every operationally significant detail.

Follow the semantic and formatting rules of the document-optimization procedure of the skill that ships this tool, and the governing documents listed above, which outrank it.

Keep every requirement, prohibition, permission, default, condition, exception, order, and verification step with its original authority and scope.

Keep protected spans byte-identical unless the manifest allows otherwise.

Keep the document's line layout - one logical line per paragraph or list item where the document uses that layout, and aligned tables.

Leave the document unchanged when it is already concise, and record that decision with the mark command."""


def render_brief(root: Path, stage: Path, doc: dict, spans: dict,
                 governing: list[str]) -> str:
    enc = doc["encoding"]
    fences = ", ".join(f"{item['start']}-{item['end']}"
                       for item in spans["fences"]) or "none"
    front = (f"lines {spans['frontmatter']['start']}-"
             f"{spans['frontmatter']['end']}" if spans["frontmatter"]
             else "none")
    headings = "\n".join(f"  - {'#' * item['level']} {item['text']}"
                         for item in spans["headings"]) or "  - none"
    related = doc["related"]
    lines = [
        "# Optimization Brief",
        "",
        f"- Document: `{doc['path']}`",
        f"- Classification: `{doc['classification']}`",
        f"- Source: `{root / doc['path']}`",
        f"- Original copy: `{stage / 'original' / doc['path']}`",
        f"- Candidate path: `{stage / 'candidate' / doc['path']}`",
        f"- Trace path: `{stage / 'trace' / doc['path']}.json`",
        f"- Encoding: utf-8, BOM {'yes' if enc['bom'] else 'no'}, "
        f"EOL {enc['eol']}, final newline "
        f"{'yes' if enc['final_newline'] else 'no'} - apply restores these",
        f"- Size: {doc['metrics']['bytes']} bytes, "
        f"{doc['metrics']['words']} words, "
        f"{doc['metrics']['lines']} lines",
        "",
        "## Governing Documents",
        "",
    ]
    lines += [f"- `{item}`" for item in governing] or ["- none found"]
    lines += [
        "",
        "## Related Documents",
        "",
        "- References: " + (", ".join(f"`{item}`" for item in
                                      related["references"]) or "none"),
        "- Referenced by: " + (", ".join(f"`{item}`" for item in
                                         related["referenced_by"]) or "none"),
        "",
        "## Protected Spans",
        "",
        f"- Frontmatter: {front}",
        f"- Fenced blocks: {len(spans['fences'])} (lines {fences})",
        f"- HTML comments: {len(spans['comments'])}",
        f"- Inline code spans: {len(set(spans['code_spans']))} distinct",
        f"- Link targets: {len(set(spans['links']))} distinct, "
        f"URLs: {len(set(spans['urls']))} distinct",
        f"- Quoted literals: {len(set(spans['quotes']))} distinct",
        f"- Numbers outside code: {len(set(spans['numbers']))} distinct",
        f"- Tables: {len(spans['tables'])}, column counts "
        f"{[item['columns'] for item in spans['tables']]}",
        "- Headings, kept in order and at their level:",
        headings,
        "",
        "## Objective",
        "",
        OBJECTIVE,
        "",
        "## Output",
        "",
        "Write the full candidate to the candidate path, then the trace:",
        "",
        "```json",
        json.dumps({"status": "optimized",
                    "summary": "one sentence on what changed",
                    "changes": [{"original": "verbatim original clause",
                                 "candidate": "verbatim replacement",
                                 "reason": "why the meaning is unchanged"}],
                    "conflicts": [{"description": "unresolved rule clash",
                                   "source": "path#section"}],
                    "structural": ["optional opportunity, never applied"]},
                   indent=2),
        "```",
        "",
        "Record a document left as is with the mark command instead of a "
        "candidate.",
        "",
    ]
    return "\n".join(lines)


def render_queue(manifest: dict) -> str:
    docs = [doc for doc in manifest["documents"]
            if doc["status"] == "candidate"]
    docs.sort(key=lambda doc: (QUEUE_PRIORITY.index(doc["classification"])
                               if doc["classification"] in QUEUE_PRIORITY
                               else len(QUEUE_PRIORITY), doc["path"]))
    rows = [[str(index), f"`{doc['path']}`", doc["classification"],
             str(doc["metrics"]["bytes"])]
            for index, doc in enumerate(docs, 1)]
    others = [[f"`{doc['path']}`", doc["status"], doc["reason"]]
              for doc in manifest["documents"] if doc["status"] != "candidate"]
    text = ["# Processing Queue", "",
            f"Target: `{manifest['target']}`", "",
            "Process the rows in order, read each brief under `brief/`, "
            "and record a candidate or a mark for every row.", "",
            md_table(["#", "Document", "Class", "Bytes"], rows), ""]
    if others:
        text += ["## Not Queued", "",
                 md_table(["Document", "Status", "Reason"], others), ""]
    return "\n".join(text)


def load_stage(raw: str) -> tuple[Path, dict] | None:
    stage = Path(raw).resolve()
    manifest = stage / "manifest.json"
    if not manifest.is_file():
        return None
    return stage, read_json(manifest)


def cmd_mark(args: argparse.Namespace) -> int:
    loaded = load_stage(args.stage)
    if loaded is None:
        return die(f"no manifest in {args.stage}")
    stage, manifest = loaded
    rel = args.document.replace("\\", "/")
    doc = next((item for item in manifest["documents"]
                if item["path"] == rel), None)
    if doc is None or doc["status"] != "candidate":
        return die(f"not a queued document: {rel}")
    if args.status not in ("unchanged", "blocked"):
        return die("mark accepts --status unchanged or blocked")
    trace = {"status": args.status, "summary": args.reason, "changes": [],
             "conflicts": [{"description": item, "source": ""}
                           for item in args.conflict],
             "structural": args.structural}
    write_json(stage / "trace" / f"{rel}.json", trace)
    candidate = stage / "candidate" / rel
    if candidate.exists():
        candidate.unlink()
    print(f"MARKED {args.status} {rel}")
    return 0


VERBOSE_PHRASES = [
    ("in order to", "to"), ("so as to", "to"), ("is able to", "can"),
    ("are able to", "can"), ("has the ability to", "can"),
    ("make sure that", "ensure"), ("make sure", "ensure"),
    ("in the event that", "if"), ("in case of", "for"),
    ("prior to", "before"), ("subsequent to", "after"),
    ("due to the fact that", "because"), ("for the purpose of", "for"),
    ("with regard to", "about"), ("with respect to", "about"),
    ("a number of", "several"), ("at this point in time", "now"),
    ("in addition to", "besides"), ("is responsible for", "owns"),
    ("it is important to", "drop the lead-in"),
    ("it should be noted that", "drop the lead-in"),
    ("note that", "drop the lead-in"), ("please", "review"),
    ("basically", "review"), ("simply", "review"), ("actually", "review"),
]
TECHNIQUES = {"drop the lead-in": "drop the lead-in if the rule stands alone",
              "review": "review - drop only when it adds no meaning"}
ROLE_RE = re.compile(r"^\s*(you are an?|act as an?|as an? [a-z ]+ agent,)\b", re.I)
SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+(?=[A-Z`])")
LONG_SENTENCE_WORDS = 45


def prose_lines(text: str) -> list[tuple[int, str]]:
    """Return (line number, text) for prose, list, and quote lines."""
    lines = text.split("\n")
    result, fence, front = [], False, lines[:1] == ["---"]
    for number, line in enumerate(lines, 1):
        if front:
            if number > 1 and line.strip() in ("---", "..."):
                front = False
            continue
        if FENCE_RE.match(line):
            fence = not fence
            continue
        stripped = line.strip()
        if fence or not stripped or stripped.startswith(("|", "#", "<!--")):
            continue
        result.append((number, line))
    return result


def sentence_key(sentence: str) -> str:
    return re.sub(r"\W+", " ", strip_code(sentence).lower()).strip()


def find_opportunities(text: str) -> list[dict]:
    findings = []
    lines = prose_lines(text)
    openings: list[tuple[int, str]] = []
    for number, line in lines:
        plain = strip_code(line)
        lower = plain.lower()
        for phrase, fix in VERBOSE_PHRASES:
            for _ in re.finditer(r"\b" + re.escape(phrase) + r"\b", lower):
                special = fix in TECHNIQUES
                saving = 0 if fix == "review" else len(phrase) - (
                    0 if special else len(fix))
                findings.append({"line": number, "class": "verbose-phrase",
                                 "excerpt": phrase,
                                 "technique": TECHNIQUES[fix] if special
                                 else f"replace with '{fix}'",
                                 "bytes": max(saving, 0)})
        if ROLE_RE.match(LIST_RE.sub("", plain)):
            findings.append({"line": number, "class": "role-declaration",
                             "excerpt": plain.strip()[:80],
                             "technique": "keep only when it changes behavior, "
                                          "otherwise remove",
                             "bytes": len(plain.strip())})
        for sentence in SENTENCE_SPLIT_RE.split(LIST_RE.sub("", line).strip()):
            words = len(strip_code(sentence).split())
            if words > LONG_SENTENCE_WORDS:
                findings.append({"line": number, "class": "long-sentence",
                                 "excerpt": " ".join(sentence.split()[:10])
                                 + " ...",
                                 "technique": f"{words} words - split into "
                                              f"separate rules or a list",
                                 "bytes": 0})
        stem = " ".join(LIST_RE.sub("", plain).lower().split()[:2])
        openings.append((number, stem))
    run_start, run_len = 0, 1
    for index in range(1, len(openings) + 1):
        same = (index < len(openings) and openings[index][1]
                and openings[index][1] == openings[index - 1][1])
        if same:
            run_len += 1
            continue
        if run_len >= 3:
            first = openings[run_start]
            findings.append({"line": first[0], "class": "repeated-pattern",
                             "excerpt": f"{run_len} lines open with "
                                        f"'{first[1]}'",
                             "technique": "merge into one rule, list, or "
                                          "decision table if clearer",
                             "bytes": 0})
        run_start, run_len = index, 1
    seen: dict[str, int] = {}
    for number, line in lines:
        for sentence in SENTENCE_SPLIT_RE.split(LIST_RE.sub("", line).strip()):
            key = sentence_key(sentence)
            if len(key.split()) < 8:
                continue
            if key in seen:
                findings.append({"line": number, "class": "duplicate-in-file",
                                 "excerpt": " ".join(sentence.split()[:10])
                                 + " ...",
                                 "technique": f"repeats line {seen[key]} - "
                                              f"keep one unless both are "
                                              f"needed where they load",
                                 "bytes": len(sentence)})
            else:
                seen[key] = number
    return sorted(findings, key=lambda item: (item["line"], item["class"]))


def cross_file_duplicates(texts: dict[str, str]) -> dict[str, list[str]]:
    owners: dict[str, list[str]] = {}
    for rel, text in texts.items():
        for number, line in prose_lines(text):
            for sentence in SENTENCE_SPLIT_RE.split(
                    LIST_RE.sub("", line).strip()):
                key = sentence_key(sentence)
                if len(key.split()) >= 8:
                    owners.setdefault(key, []).append(f"{rel}:{number}")
    return {key: places for key, places in owners.items()
            if len({place.rsplit(":", 1)[0] for place in places}) > 1}


def cmd_propose(args: argparse.Namespace) -> int:
    loaded = load_stage(args.stage)
    if loaded is None:
        return die(f"no manifest in {args.stage}")
    stage, manifest = loaded
    docs = [doc for doc in manifest["documents"]
            if doc["status"] == "candidate"]
    docs.sort(key=lambda doc: (QUEUE_PRIORITY.index(doc["classification"])
                               if doc["classification"] in QUEUE_PRIORITY
                               else len(QUEUE_PRIORITY), doc["path"]))
    texts = {doc["path"]: decode((stage / "original" / doc["path"])
                                 .read_bytes())["text"] for doc in docs}
    duplicates = cross_file_duplicates(texts)
    dup_count: dict[str, int] = {}
    for places in duplicates.values():
        for place in places:
            rel = place.rsplit(":", 1)[0]
            dup_count[rel] = dup_count.get(rel, 0) + 1
    rows, details, total_bytes, total_findings = [], [], 0, 0
    data = {"documents": [], "cross_file_duplicates": []}
    for doc in docs:
        findings = find_opportunities(texts[doc["path"]])
        saving = sum(item["bytes"] for item in findings)
        total_bytes += saving
        total_findings += len(findings)
        counts: dict[str, int] = {}
        for item in findings:
            counts[item["class"]] = counts.get(item["class"], 0) + 1
        shared = dup_count.get(doc["path"], 0)
        action = ("candidate rewrite" if findings or shared
                  else "likely unchanged")
        rows.append([f"`{doc['path']}`", doc["classification"],
                     str(doc["metrics"]["bytes"]), str(len(findings)),
                     str(shared), f"~{saving}", action])
        data["documents"].append({"path": doc["path"], "findings": findings,
                                  "shared_sentences": shared,
                                  "estimated_bytes": saving})
        if findings:
            details += [f"### {doc['path']}", ""]
            details.append(md_table(
                ["Line", "Class", "Excerpt", "How"],
                [[str(item["line"]), item["class"],
                  item["excerpt"].replace("|", "\\|"),
                  item["technique"].replace("|", "\\|")]
                 for item in findings[:args.limit]]))
            if len(findings) > args.limit:
                details += ["", f"{len(findings) - args.limit} more findings "
                                f"in proposal.json."]
            details.append("")
    dup_lines = []
    for key, places in sorted(duplicates.items(),
                              key=lambda item: -len(item[1]))[:args.limit]:
        dup_lines.append(f"- {len(places)} copies: " + ", ".join(
            f"`{place}`" for place in places[:6]))
        data["cross_file_duplicates"].append({"places": places,
                                              "sentence_key": key})
    text = [
        "# Optimization Proposal", "",
        f"Target: `{manifest['target']}`", "",
        f"Detection found {total_findings} findings across {len(docs)} "
        f"queued documents and {len(duplicates)} sentences repeated across "
        f"files.", "",
        f"Mechanical phrase savings alone estimate about {total_bytes} bytes "
        f"- an estimate from the source text, not a measured result, and "
        f"semantic rewrites change the real figure.", "",
        "Detection is a heuristic guide for the agent, never an automatic "
        "edit - each finding still passes the semantic rules, and a "
        "duplicate stays when each copy is needed where it loads.", "",
        "## Documents", "",
        md_table(["Document", "Class", "Bytes", "Findings", "Shared",
                  "Est. saving", "Proposed action"], rows), "",
        "## Repeated Across Files", "",
    ] + (dup_lines or ["- None found."]) + ["", "## Findings By Document", ""]
    text += details or ["No document has detected findings.", ""]
    text += ["## Not Queued", ""] + [
        f"- `{doc['path']}` - {doc['status']}, {doc['reason']}"
        for doc in manifest["documents"] if doc["status"] != "candidate"
    ] + [""]
    write_text(stage / "proposal.md", "\n".join(text))
    write_json(stage / "proposal.json", data)
    print(f"proposal={stage / 'proposal.md'}")
    print(f"STATUS PROPOSED documents={len(docs)} findings={total_findings} "
          f"cross_file_duplicates={len(duplicates)} "
          f"estimated_phrase_bytes={total_bytes}")
    return 0


def evaluate(stage: Path, manifest: dict) -> list[dict]:
    """Validate every queued document's decision and candidate."""
    root = Path(manifest["target"])
    allowed = set(manifest.get("allow_protected") or [])
    counter = (make_counter(manifest["token_counter"]["command"],
                            manifest["token_counter"]["name"])
               if manifest.get("token_counter") else None)
    results = []
    for doc in manifest["documents"]:
        if doc["status"] != "candidate":
            continue
        rel = doc["path"]
        trace_path = stage / "trace" / f"{rel}.json"
        candidate_path = stage / "candidate" / rel
        result = {"path": rel, "decision": None, "verdict": None,
                  "failures": [], "warnings": [], "metrics": None,
                  "candidate_sha256": None, "trace": None}
        trace = None
        if trace_path.is_file():
            try:
                trace = read_json(trace_path)
            except (OSError, json.JSONDecodeError) as error:
                result["failures"].append(f"trace-unreadable: {error}")
        result["trace"] = trace
        if not candidate_path.is_file():
            status = (trace or {}).get("status")
            if status in ("unchanged", "blocked"):
                result.update(decision=status, verdict=status)
            else:
                result.update(decision="pending", verdict="pending")
            results.append(result)
            continue
        original = decode((stage / "original" / rel).read_bytes())
        cand = decode(candidate_path.read_bytes())
        if not cand["utf8"]:
            result["failures"].append("candidate-not-utf8")
            result.update(decision="optimized", verdict="rejected")
            results.append(result)
            continue
        if cand["text"] == original["text"]:
            result.update(decision="unchanged", verdict="unchanged")
            results.append(result)
            continue
        result["decision"] = (trace or {}).get("status", "optimized")
        if result["decision"] not in ("optimized", "partial"):
            result["failures"].append(
                f"trace-status-conflict: candidate exists but trace says "
                f"{result['decision']}")
        if not trace or not trace.get("summary") or not trace.get("changes"):
            result["failures"].append(
                "trace-missing: a changed candidate needs a summary and at "
                "least one change entry")
        compare(original["text"], cand["text"], rel, root, allowed, result)
        if original["eol"] == "mixed":
            result["failures"].append(
                "eol-mixed: original line endings are mixed and cannot be "
                "restored deterministically")
        restored = encode_like(cand["text"], original)
        result["candidate_sha256"] = sha256(restored)
        result["metrics"] = measure(cand["text"], counter)
        with tempfile.TemporaryDirectory() as tmp:
            probe = Path(tmp) / Path(rel).name
            probe.write_bytes(restored)
            after = format_table_check(probe)
        before = manifest.get("baseline_checks", {}).get(rel, "unavailable")
        if after == "fail" and before == "pass":
            result["failures"].append(
                "table-format: format-table.py --check fails on the candidate "
                "but passed on the original")
        result["verdict"] = "rejected" if result["failures"] else "valid"
        results.append(result)
    return results


def compare(old_text: str, new_text: str, rel: str, root: Path,
            allowed: set[str], result: dict) -> None:
    old, new = analyze(old_text), analyze(new_text)
    fail, warn = result["failures"].append, result["warnings"].append
    protected_ok = rel in allowed
    note = warn if protected_ok else fail
    if old["frontmatter"] != new["frontmatter"]:
        note("frontmatter-changed: metadata is protected")
    if sorted(item["text"] for item in old["fences"]) != sorted(
            item["text"] for item in new["fences"]):
        note("fence-changed: fenced blocks are protected")
    if sorted(old["comments"]) != sorted(new["comments"]):
        note("comment-changed: HTML comments are protected")
    for label, key in (("code-span", "code_spans"), ("link", "links"),
                       ("url", "urls"), ("quoted-literal", "quotes"),
                       ("number", "numbers")):
        lost = sorted(set(old[key]) - set(new[key]))
        if lost:
            fail(f"{label}-lost: {', '.join(lost[:8])}"
                 + (" ..." if len(lost) > 8 else ""))
    fewer = sorted(span for span in set(old["code_spans"]) & set(
        new["code_spans"]) if new["code_spans"].count(span)
        < old["code_spans"].count(span))
    if fewer:
        warn(f"code-span-fewer: {', '.join(fewer[:8])} - confirm each "
             f"removed occurrence was a duplicate")
    added = sorted(set(new["code_spans"]) - set(old["code_spans"]))
    if added:
        warn(f"code-span-added: {', '.join(added[:8])} - confirm each "
             f"literal exists")
    base = (root / rel).parent
    for target in sorted(set(new["links"]) - set(old["links"])):
        if re.match(r"^[a-z][a-z0-9+.-]*:", target, re.I) or target.startswith(
                "#"):
            continue
        if not (base / target.split("#", 1)[0]).exists():
            fail(f"link-broken: {target}")
    old_heads = [(item["level"], item["text"]) for item in old["headings"]]
    new_heads = [(item["level"], item["text"]) for item in new["headings"]]
    iterator = iter(new_heads)
    if not all(item in iterator for item in old_heads):
        missing = [item for item in old_heads if item not in new_heads]
        fail("heading-lost-or-reordered: "
             + (", ".join(text for _, text in missing) or "order changed"))
    old_shape = [item["columns"] for item in old["tables"]]
    new_shape = [item["columns"] for item in new["tables"]]
    if old_shape != new_shape:
        fail(f"table-shape: column counts {old_shape} became {new_shape}")
    elif any(a["aligned"] and not b["aligned"]
             for a, b in zip(old["tables"], new["tables"])):
        fail("table-alignment: an aligned table lost source-width alignment")
    if new["continuations"] > old["continuations"]:
        (fail if old["continuations"] == 0 else warn)(
            f"hard-wrap: prose continuation lines {old['continuations']} -> "
            f"{new['continuations']}")
    if new["trailing_whitespace"] > old["trailing_whitespace"]:
        fail("trailing-whitespace: candidate adds trailing whitespace")
    if new["tabs"] > old["tabs"]:
        warn("tabs-added")
    if new["joined_sentences"] > old["joined_sentences"]:
        warn(f"sentence-join: multi-sentence lines {old['joined_sentences']} "
             f"-> {new['joined_sentences']}")
    if new["semicolons"] > old["semicolons"]:
        warn("semicolon-added: check the style rule for prose semicolons")
    if new["list_continuations"] != old["list_continuations"]:
        warn(f"list-continuation: {old['list_continuations']} -> "
             f"{new['list_continuations']} intentional list line breaks")
    drops = {word: (old["keywords"].get(word, 0), new["keywords"].get(word, 0))
             for word in NORMATIVE_WORDS
             if new["keywords"].get(word, 0) < old["keywords"].get(word, 0)}
    strong = {word: counts for word, counts in drops.items()
              if word in STRONG_WORDS}
    if strong:
        warn("normative-drop: " + ", ".join(
            f"{word} {a}->{b}" for word, (a, b) in sorted(strong.items()))
             + " - confirm each against the trace")
    old_drift = anchor_drift(old["contents"], old["headings"])
    new_drift = anchor_drift(old["contents"] and new["contents"],
                             new["headings"])
    limit = max([value for value in old_drift.values() if value is not None]
                + [2])
    for name, value in new_drift.items():
        if value is None or value > limit:
            actual = next((item["line"] for item in new["headings"]
                           if item["text"] == name), None)
            fail(f"contents-anchor: '{name}' should point at line {actual}")
    if len(new_text.encode("utf-8")) > len(old_text.encode("utf-8")):
        warn("size-grew: the candidate is larger than the original")


def cmd_check(args: argparse.Namespace) -> int:
    loaded = load_stage(args.stage)
    if loaded is None:
        return die(f"no manifest in {args.stage}")
    stage, manifest = loaded
    results = evaluate(stage, manifest)
    write_json(stage / "check.json", {"checked": now_stamp(),
                                      "results": results})
    if args.json:
        print(json.dumps(results, indent=2, ensure_ascii=False))
    else:
        for item in results:
            print(f"{item['verdict']:<9} {item['path']}")
            for failure in item["failures"]:
                print(f"  FAIL {failure}")
            for warning in item["warnings"]:
                print(f"  WARN {warning}")
    counts: dict[str, int] = {}
    for item in results:
        counts[item["verdict"]] = counts.get(item["verdict"], 0) + 1
    print("SUMMARY " + " ".join(f"{key}={value}"
                                for key, value in sorted(counts.items())))
    blocked = counts.get("rejected", 0) + counts.get("pending", 0)
    print("STATUS OK" if not blocked else "STATUS INCOMPLETE")
    return 0 if not blocked else 1


VERSION_COMMENT_RE = re.compile(
    r"(<!--\s*Version:\s*)(\d+)\.(\d+)\.(\d+)(\s*\|\s*Date:\s*)"
    r"\d{4}-\d{2}-\d{2}")


def bump_version_comment(text: str, today: str) -> str:
    """Bump a document's own HTML version comment once - patch rolls at 9."""
    def repl(match: re.Match) -> str:
        major, minor, patch = (int(match.group(i)) for i in (2, 3, 4))
        patch += 1
        if patch > 9 and minor <= 9:
            patch, minor = 0, minor + 1
        if minor > 9 and major <= 9:
            minor, major = 0, major + 1
        return (f"{match.group(1)}{major}.{minor}.{patch}{match.group(5)}"
                f"{today}")
    return VERSION_COMMENT_RE.sub(repl, text, count=1)


def atomic_write(path: Path, data: bytes, mode: int | None) -> None:
    handle, tmp = tempfile.mkstemp(dir=str(path.parent),
                                   prefix=f".{path.name}.", suffix=".tmp")
    try:
        with os.fdopen(handle, "wb") as out:
            out.write(data)
        if mode is not None:
            os.chmod(tmp, mode)
        else:
            shutil.copymode(path, tmp)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.unlink(tmp)


def cmd_apply(args: argparse.Namespace) -> int:
    loaded = load_stage(args.stage)
    if loaded is None:
        return die(f"no manifest in {args.stage}")
    stage, manifest = loaded
    root = Path(manifest["target"])
    previous = (read_json(stage / "apply.json")
                if (stage / "apply.json").is_file() else {"applied": []})
    done = {item["path"] for item in previous["applied"]}
    docs = {doc["path"]: doc for doc in manifest["documents"]}
    results = evaluate(stage, manifest)
    outcome, failed = [], 0
    for item in results:
        if item["verdict"] != "valid" or item["path"] in done:
            continue
        rel = item["path"]
        doc = docs[rel]
        target = root / rel
        current = target.read_bytes() if target.is_file() else None
        if current is None or sha256(current) != doc["sha256"]:
            outcome.append({"path": rel, "result": "skipped-source-changed"})
            failed += 1
            continue
        enc = decode(current)
        text = decode((stage / "candidate" / rel).read_bytes())["text"]
        if args.bump_version_comments:
            text = bump_version_comment(text, dt.date.today().isoformat())
        data = encode_like(text, enc)
        if not args.write:
            outcome.append({"path": rel, "result": "would-write",
                            "bytes": f"{len(current)}->{len(data)}"})
            continue
        try:
            atomic_write(target, data, doc.get("mode"))
        except OSError as error:
            outcome.append({"path": rel, "result": f"write-failed: {error}"})
            failed += 1
            continue
        if sha256(target.read_bytes()) != sha256(data):
            atomic_write(target, current, doc.get("mode"))
            outcome.append({"path": rel, "result": "restored-after-mismatch"})
            failed += 1
            continue
        outcome.append({"path": rel, "result": "written",
                        "before_sha256": doc["sha256"],
                        "after_sha256": sha256(data),
                        "decision": item["decision"]})
    if args.write:
        previous["applied"] += [item for item in outcome
                                if item["result"] == "written"]
        previous["updated"] = now_stamp()
        write_json(stage / "apply.json", previous)
    for item in outcome:
        extra = f" {item['bytes']}" if "bytes" in item else ""
        print(f"{item['result']:<24} {item['path']}{extra}")
    skipped = [item["path"] for item in results
               if item["verdict"] in ("rejected", "pending")]
    for rel in skipped:
        print(f"{'not-applied':<24} {rel}")
    mode = "WRITE" if args.write else "DRY-RUN"
    print(f"STATUS {mode} {'OK' if not failed else 'FAILED'} "
          f"changes={len(outcome)} not_applied={len(skipped)}")
    return 0 if not failed else 1


def cmd_restore(args: argparse.Namespace) -> int:
    loaded = load_stage(args.stage)
    if loaded is None:
        return die(f"no manifest in {args.stage}")
    stage, manifest = loaded
    root = Path(manifest["target"])
    record_path = stage / "apply.json"
    if not record_path.is_file():
        print("STATUS NOTHING-APPLIED")
        return 0
    record = read_json(record_path)
    docs = {doc["path"]: doc for doc in manifest["documents"]}
    keep, failed = [], 0
    for item in record["applied"]:
        rel = item["path"]
        if args.only and rel not in args.only:
            keep.append(item)
            continue
        target = root / rel
        current = sha256(target.read_bytes()) if target.is_file() else None
        if current != item["after_sha256"]:
            print(f"{'refused-changed-since':<24} {rel}")
            keep.append(item)
            failed += 1
            continue
        if not args.write:
            print(f"{'would-restore':<24} {rel}")
            keep.append(item)
            continue
        atomic_write(target, (stage / "original" / rel).read_bytes(),
                     docs[rel].get("mode"))
        print(f"{'restored':<24} {rel}")
    if args.write:
        record["applied"] = keep
        record["updated"] = now_stamp()
        write_json(record_path, record)
    print(f"STATUS {'WRITE' if args.write else 'DRY-RUN'} "
          f"{'OK' if not failed else 'PARTIAL'}")
    return 0 if not failed else 1


def cmd_verify(args: argparse.Namespace) -> int:
    loaded = load_stage(args.stage)
    if loaded is None:
        return die(f"no manifest in {args.stage}")
    stage, manifest = loaded
    root = Path(manifest["target"])
    filters = manifest["filters"]
    counter = (make_counter(manifest["token_counter"]["command"],
                            manifest["token_counter"]["name"])
               if manifest.get("token_counter") else None)
    report_path = (Path(args.report).resolve() if args.report
                   else Path(manifest["report"]) if manifest.get("report")
                   else stage / "report.md")
    skip = [stage, report_path.parent] if is_within(report_path, root) \
        else [stage]
    current_docs, _ = discover(root, filters["include"], filters["exclude"],
                               filters["include_nested"], skip,
                               set(filters["unprotect"]))
    current = {doc["path"]: doc for doc in current_docs}
    applied = {item["path"]: item for item in
               (read_json(stage / "apply.json")["applied"]
                if (stage / "apply.json").is_file() else [])}
    checks = {item["path"]: item for item in evaluate(stage, manifest)}
    final, problems = [], 0
    for doc in manifest["documents"]:
        rel = doc["path"]
        now = current.get(rel)
        row = {"path": rel, "classification": doc["classification"],
               "before": doc["metrics"], "after": None, "status": None,
               "validation": "", "note": doc.get("reason", "")}
        if now is None:
            row.update(status="missing", validation="document disappeared")
            problems += 1
            final.append(row)
            continue
        row["after"] = measure(now["text"], counter) if now["text"] else None
        check = checks.get(rel)
        if rel in applied:
            if now["sha256"] != applied[rel]["after_sha256"]:
                row.update(status="drifted",
                           validation="file changed after apply")
                problems += 1
            else:
                row["status"] = check["decision"] if check else "optimized"
                tables = format_table_check(root / rel)
                row["validation"] = ("checks passed, tables "
                                     f"{tables}")
                if tables == "fail" and manifest.get(
                        "baseline_checks", {}).get(rel) == "pass":
                    row["validation"] = "table formatting not idempotent"
                    problems += 1
        elif doc["status"] != "candidate":
            row["status"] = doc["status"]
            row["validation"] = "not processed"
        else:
            verdict = check["verdict"] if check else "pending"
            row["status"] = {"valid": "pending-apply", "rejected": "rejected",
                             "unchanged": "unchanged", "blocked": "blocked",
                             "pending": "pending"}.get(verdict, verdict)
            if check and check["failures"]:
                row["validation"] = "; ".join(check["failures"])
            if row["status"] in ("pending", "pending-apply"):
                problems += 1
            if now["sha256"] != doc["sha256"]:
                row["note"] = "changed outside this run"
        final.append(row)
    new_docs = sorted(set(current) - {doc["path"]
                                      for doc in manifest["documents"]})
    result = {"verified": now_stamp(), "documents": final,
              "new_documents": new_docs,
              "baseline": manifest["baseline"],
              "final": totals(final, "after"), "problems": problems}
    write_json(stage / "verify.json", result)
    write_text(report_path, render_report(manifest, result, checks))
    for row in final:
        print(f"{row['status']:<14} {row['path']}")
    for rel in new_docs:
        print(f"{'new':<14} {rel}")
    print(f"report={report_path}")
    print(f"STATUS {'OK' if not problems else 'INCOMPLETE'} "
          f"problems={problems}")
    return 0 if not problems else 1


def render_report(manifest: dict, result: dict, checks: dict) -> str:
    base, final = result["baseline"], result["final"]
    statuses: dict[str, int] = {}
    for row in result["documents"]:
        statuses[row["status"]] = statuses.get(row["status"], 0) + 1
    counter = manifest.get("token_counter")
    tokens_measured = counter is not None and base["tokens"] is not None \
        and final["tokens"] is not None
    def delta(row: dict, key: str) -> str:
        if not row["before"] or not row["after"]:
            return "-"
        value = row["after"][key] - row["before"][key] if (
            row["after"][key] is not None and row["before"][key] is not None
        ) else None
        return "-" if value is None else signed(value)
    rows = [[f"`{row['path']}`", row["classification"], row["status"],
             delta(row, "bytes"), delta(row, "words"),
             delta(row, "tokens") if tokens_measured else "n/m",
             row["validation"] or row["note"] or "-"]
            for row in result["documents"]]
    edits, conflicts, structural, rejected = [], [], [], []
    for rel, check in sorted(checks.items()):
        trace = check.get("trace") or {}
        if check["verdict"] == "rejected":
            rejected.append(f"- `{rel}` - {'; '.join(check['failures'])}")
        if trace.get("summary") and check["decision"] in ("optimized",
                                                          "partial"):
            edits.append(f"- `{rel}` - {trace['summary']}")
        for item in trace.get("conflicts") or []:
            conflicts.append(f"- `{rel}` - {item.get('description', '')}"
                             + (f" ({item['source']})"
                                if item.get("source") else ""))
        for item in trace.get("structural") or []:
            structural.append(f"- `{rel}` - {item}")
    token_text = (f"Token counts come from `{counter['name']}`."
                  if tokens_measured else
                  "Token counts were not measured - no tokenizer was "
                  "configured, and the chars/4 figures below are estimates, "
                  "not token counts.")
    metrics = md_table(
        ["Measure", "Baseline", "Final", "Delta"],
        [[label, str(base[key]), str(final[key]),
          signed(final[key] - base[key])]
         for label, key in (("Documents", "documents"), ("Bytes", "bytes"),
                            ("Words", "words"), ("Lines", "lines"),
                            ("Logical lines", "logical_lines"),
                            ("Estimated tokens (chars/4)",
                             "token_estimate"))]
        + ([["Tokens", str(base["tokens"]), str(final["tokens"]),
             signed(final["tokens"] - base["tokens"])]]
           if tokens_measured else []))
    status_text = ", ".join(f"{key} {value}"
                            for key, value in sorted(statuses.items()))
    stage = manifest["stage"]
    target = manifest["target"]
    lines = [
        "# Document Optimization Report", "",
        "## Executive Summary", "",
        f"The run reviewed {len(result['documents'])} Markdown documents and "
        f"assigned these final statuses: {status_text}.", "",
        f"Static size moved from {base['bytes']} to {final['bytes']} bytes "
        f"({signed(final['bytes'] - base['bytes'])}) and from "
        f"{base['words']} to {final['words']} words.", "",
        f"Verification recorded {result['problems']} open problems.", "",
        "## Target And Scope", "",
        f"Target: `{target}`", "",
        f"Filters: include {manifest['filters']['include'] or ['all']}, "
        f"exclude {manifest['filters']['exclude'] or ['none']}, nested "
        f"repositories {'included' if manifest['filters']['include_nested'] else 'excluded'}.",
        "",
        "Excluded directories: " + (", ".join(
            f"`{item['path']}` ({item['reason']})"
            for item in manifest["excluded_dirs"]) or "none") + ".", "",
        "Governing documents: " + (", ".join(
            f"`{item}`" for item in manifest["governing"]) or "none") + ".",
        "",
        "## Utility Implementation And Usage", "",
        "The run used `scripts/optimize-docs.py`, which stages originals, "
        "hands each document to the host agent through a brief, validates "
        "candidates deterministically, and applies them atomically.", "",
        "```bash",
        f"python3 scripts/optimize-docs.py plan {target} --stage {stage}",
        f"python3 scripts/optimize-docs.py check {stage}",
        f"python3 scripts/optimize-docs.py apply {stage} --write",
        f"python3 scripts/optimize-docs.py verify {stage}",
        "```", "",
        "## Optimization Method", "",
        "The host agent rewrote prose under the document-optimization "
        "procedure, and the tool rejected any candidate that lost a "
        "protected span, heading, link, literal, number, table shape, "
        "alignment, or line layout, or that lacked a requirement trace.", "",
        "## Baseline And Final Measurements", "",
        token_text, "",
        metrics, "",
        "## Per-Document Results", "",
        md_table(["Document", "Class", "Status", "Bytes", "Words", "Tokens",
                  "Validation"], rows), "",
    ]
    if edits:
        lines += ["Edits:", ""] + edits + [""]
    lines += [
        "## Validation And Behavioral Evidence", "",
        "Deterministic validation covered protected spans, references, "
        "headings, tables, line layout, encoding, BOM, line endings, and "
        "the final newline.", "",
        "Behavioral evaluation: TBD - record the regression prompts or "
        "model comparisons that ran, or state that none ran.", "",
        "## Unresolved Conflicts And Rejected Changes", "",
    ]
    lines += (conflicts or ["- No unresolved conflicts were recorded."]) + [""]
    lines += (rejected or ["- No candidate was rejected."]) + [""]
    lines += ["## Structural Optimization Opportunities", ""]
    lines += (structural or ["- None recorded."]) + [""]
    lines += ["## Final Assessment", "",
              "TBD - the agent states whether the run met the acceptance "
              "criteria and names any residual risk.", ""]
    if result["new_documents"]:
        lines[-1:-1] = ["New documents found during verification: " + ", ".join(
            f"`{item}`" for item in result["new_documents"]) + ".", ""]
    return "\n".join(lines)


# --------------------------------------------------------------------- main

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="optimize-docs.py",
        description="Staged, agent-driven optimization of skill Markdown "
                    "documents. Exit 0 = ok, 1 = findings or failures, "
                    "2 = usage error.")
    sub = parser.add_subparsers(dest="command", required=True)
    scan = sub.add_parser("scan", help="inventory, classify, and measure")
    scan.add_argument("target")
    scan.add_argument("--json", action="store_true")
    common_filters(scan)
    plan = sub.add_parser("plan", help="stage originals, briefs, and queue")
    plan.add_argument("target")
    plan.add_argument("--stage", help="empty stage directory outside the "
                                      "target, default: the skill's work/")
    plan.add_argument("--report", help="report path written by verify")
    plan.add_argument("--allow-protected", action="append", default=[],
                      metavar="REL",
                      help="authorize protected-span edits in one document")
    common_filters(plan)
    propose = sub.add_parser("propose", help="report detected opportunities "
                                             "before any rewrite")
    propose.add_argument("stage")
    propose.add_argument("--limit", type=int, default=25,
                         help="rows per table in proposal.md")
    mark = sub.add_parser("mark", help="record a document decision")
    mark.add_argument("stage")
    mark.add_argument("document")
    mark.add_argument("--status", required=True)
    mark.add_argument("--reason", required=True)
    mark.add_argument("--conflict", action="append", default=[])
    mark.add_argument("--structural", action="append", default=[])
    check = sub.add_parser("check", help="validate candidates")
    check.add_argument("stage")
    check.add_argument("--json", action="store_true")
    apply = sub.add_parser("apply", help="apply validated candidates")
    apply.add_argument("stage")
    apply.add_argument("--write", action="store_true",
                       help="replace target files, dry-run without it")
    apply.add_argument("--bump-version-comments", action="store_true",
                       help="bump each written document's own "
                            "<!-- Version: x.y.z | Date: ... --> comment")
    restore = sub.add_parser("restore", help="restore applied originals")
    restore.add_argument("stage")
    restore.add_argument("--only", action="append", default=[],
                         metavar="REL")
    restore.add_argument("--write", action="store_true")
    verify = sub.add_parser("verify", help="rescan and write the report")
    verify.add_argument("stage")
    verify.add_argument("--report")
    return parser


COMMANDS = {"scan": cmd_scan, "plan": cmd_plan, "propose": cmd_propose,
            "mark": cmd_mark,
            "check": cmd_check, "apply": cmd_apply, "restore": cmd_restore,
            "verify": cmd_verify}


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    try:
        args = parser.parse_args(argv)
    except SystemExit as error:
        return 0 if error.code == 0 else 2
    return COMMANDS[args.command](args)


if __name__ == "__main__":
    sys.stdout.reconfigure(errors="backslashreplace")
    sys.stderr.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
