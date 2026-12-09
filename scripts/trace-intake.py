#!/usr/bin/env python3
"""Trace agent intake paths through a project, skill, or folder of projects.

Usage:
  python3 scripts/trace-intake.py <target> [--host all|claude|codex|cursor|copilot|gemini|skills]
                                   [--format text|json|md|html] [--out FILE] [--depth N]
                                   [--top N] [--title TEXT] [--target-name TEXT] [--template FILE]

The tool is read-only. It discovers the instruction surfaces agent hosts load at session
start (ambient files, imports, skill and agent metadata), extracts the operations the
routing tables name, traces the document-read path of each operation, and estimates the
context each path costs. Token counts are offline estimates - a range, never a tokenizer
count.

Output formats:
  text  - compact summary (default)
  json  - the full analysis model
  md    - arc42-shaped Markdown report with Mermaid diagrams
  html  - the same report rendered through templates/intake-report.template

Exit status: 0 on success, 2 when the target is missing or holds no instruction surface.
"""

from __future__ import annotations

import argparse
import datetime as _dt
import html
import json
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

SKILL_ROOT = Path(__file__).resolve().parent.parent
TEMPLATES = {"intake": SKILL_ROOT / "templates" / "intake-report.template",
             "arc42": SKILL_ROOT / "templates" / "intake-report-arc42.template"}
DEFAULT_TEMPLATE = TEMPLATES["intake"]

PLACEHOLDER_NAMES = {"DOC", "NAME", "FILE", "PATH", "X", "FOO", "EXAMPLE", "TOPIC"}
GENERIC_NAMES = {"SKILL.md", "README.md", "AGENTS.md", "CLAUDE.md", "index.md"}
PROSE_SUFFIXES = {".md", ".mdc", ".markdown", ".txt"}
DOC_SUFFIXES = {".md", ".mdc", ".markdown", ".txt", ".toml", ".yaml", ".yml", ".json"}
SKIP_DIRS = {".git", "node_modules", "dist", "build", "coverage", "__pycache__", ".venv",
             "venv", "work", "data", ".next", ".turbo", "target", "vendor"}

# Ambient surfaces per host. Sources: Claude Code memory and skills docs, Codex AGENTS.md
# docs, Cursor rules docs, Devin Local customization and CLI rules docs, GitHub Copilot
# repository-instructions docs, Gemini CLI GEMINI.md docs, agentskills.io specification -
# see references/intake-analysis.md.
HOSTS = {
    "claude": {"files": ["CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md"],
               "rules": ".claude/rules", "skills": [".claude/skills"], "agents": ".claude/agents",
               "imports": True, "fallback": ["AGENTS.md"]},
    "codex": {"files": ["AGENTS.override.md", "AGENTS.md"], "skills": [".agents/skills"],
              "agents": ".codex/agents", "limit": 32 * 1024, "first_only": True},
    "cursor": {"files": ["AGENTS.md"], "rules": ".cursor/rules", "rule_scheme": "cursor",
               "rule_exts": (".mdc",)},
    "copilot": {"files": [".github/copilot-instructions.md", "AGENTS.md"],
                "rules": ".github/instructions"},
    "gemini": {"files": ["GEMINI.md"], "imports": True},
    "devin": {"files": ["AGENTS.md", "AGENTS.local.md", "AGENT.md", ".windsurfrules", "CLAUDE.md"],
              "rule_sets": [
                  {"root": ".devin/rules", "scheme": "trigger", "exts": (".md",)},
                  {"root": ".windsurf/rules", "scheme": "trigger", "exts": (".md",)},
                  {"root": ".cursor/rules", "scheme": "cursor", "exts": (".md", ".mdc")},
              ],
              "skills": [".agents/skills", ".devin/skills", ".windsurf/skills",
                         ".codeium/skills"],
              "skills_recursive": [".claude/skills", ".github/skills", ".codex/skills",
                                   ".kiro/skills"],
              "root_skill": True},
    "skills": {"files": [], "skills": ["skills", ".agents/skills", ".claude/skills"],
               "root_skill": True},
}

PROJECT_MARKERS = ["AGENTS.md", "CLAUDE.md", "GEMINI.md", "SKILL.md", ".windsurfrules",
                   ".github/copilot-instructions.md", ".cursor/rules", ".claude/skills",
                   ".agents/skills", ".devin/rules", ".devin/skills", ".windsurf/rules",
                   ".windsurf/skills"]

BUDGETS = {
    "ambient": 5000,        # tokens loaded every session before any task
    "skill_body": 5000,     # agentskills.io recommendation for a SKILL.md body
    "skill_lines": 500,
    "claude_md_lines": 200,  # Claude Code memory guidance
    "path": 20000,          # an operation's worst-case read path
}

TABLE_ROW = re.compile(r"^\s*\|(.+)\|\s*$")
SEPARATOR = re.compile(r"^\s*\|?\s*:?-{2,}")
LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
CODE = re.compile(r"`([^`\n]+)`")
DOC_SECTION = re.compile(r"\b([A-Z][A-Z0-9_-]{2,})#([A-Za-z][^`|,;)]*?)(?=`|\||,|;|\)|$)")
IMPORT = re.compile(r"(?:^|\s)@([\w./-]+\.\w+)")
MACRO_DEF = re.compile(r"`(\+[\w-]+)`[^.\n]*?\balso read\b(.+?)(?:\.\s|\.$|$)", re.M)
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
OP_HEADER = re.compile(r"task|request|operation|trigger|intent|when|phrase", re.I)
NON_ASCII_WORD = re.compile(r"[^\x00-\x7f]")


def estimate_tokens(text: str) -> int:
    """Offline estimate: ~4 chars per token for ASCII text, ~2 for non-ASCII characters.

    The 4-chars heuristic is sourced for English prose only - reports carry a range.
    """
    non_ascii = len(NON_ASCII_WORD.findall(text))
    return int(round((len(text) - non_ascii) / 4.0 + non_ascii / 2.0))


def token_range(tokens: int) -> tuple[int, int]:
    return int(tokens * 0.8), int(tokens * 1.35)


@dataclass
class Doc:
    rel: str
    text: str
    tokens: int = 0
    lines: int = 0
    sections: dict[str, tuple[int, int]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.tokens = estimate_tokens(self.text)
        self.lines = self.text.count("\n") + 1
        self.sections = split_sections(self.text)


def split_sections(text: str) -> dict[str, tuple[int, int]]:
    """Map a lowercase heading to (start, end) character offsets of its section."""
    out: dict[str, tuple[int, int]] = {}
    marks: list[tuple[int, int, str]] = []
    offset = 0
    fence = False
    for line in text.splitlines(keepends=True):
        if line.lstrip().startswith("```"):
            fence = not fence
        match = None if fence else HEADING.match(line)
        if match:
            marks.append((offset, len(match.group(1)), match.group(2).strip().lower()))
        offset += len(line)
    for index, (start, level, name) in enumerate(marks):
        end = len(text)
        for later_start, later_level, _ in marks[index + 1:]:
            if later_level <= level:
                end = later_start
                break
        out.setdefault(name, (start, end))
    return out


@dataclass
class Ref:
    rel: str
    section: str = ""

    @property
    def key(self) -> str:
        return f"{self.rel}#{self.section}" if self.section else self.rel


class Project:
    def __init__(self, root: Path, base: Path):
        self.root = root
        self.name = root.name if root != base else root.name
        self.rel_root = "." if root == base else root.relative_to(base).as_posix()
        self.docs: dict[str, Doc] = {}
        self.broken: dict[str, set[str]] = {}
        self.stems: dict[str, str] = {}
        self.basenames: dict[str, list[str]] = {}
        self._index()

    # -- loading ---------------------------------------------------------------------------
    def _index(self) -> None:
        for path in self._walk(self.root):
            rel = path.relative_to(self.root).as_posix()
            self.basenames.setdefault(path.name, []).append(rel)
            stem = path.stem.upper()
            if path.suffix.lower() == ".md" and stem not in self.stems:
                self.stems[stem] = rel
            elif path.suffix.lower() == ".md" and rel.startswith("docs/"):
                self.stems[stem] = rel

    def _walk(self, root: Path):
        stack = [root]
        while stack:
            current = stack.pop()
            try:
                entries = sorted(current.iterdir())
            except OSError:
                continue
            for entry in entries:
                if entry.is_dir():
                    if entry.name in SKIP_DIRS or (entry != root and (entry / ".git").exists()
                                                   and entry.parent == root and False):
                        continue
                    if len(entry.relative_to(root).parts) <= 6:
                        stack.append(entry)
                elif entry.suffix.lower() == ".md":
                    yield entry

    def doc(self, rel: str) -> Doc | None:
        rel = rel.strip("./") if rel.startswith("./") else rel
        if rel in self.docs:
            return self.docs[rel]
        path = self.root / rel
        if not path.is_file() or path.suffix.lower() not in DOC_SUFFIXES:
            return None
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            return None
        self.docs[rel] = Doc(rel, text)
        return self.docs[rel]

    def cost(self, ref: Ref) -> int:
        doc = self.doc(ref.rel)
        if doc is None:
            return 0
        if ref.section:
            span = find_section(doc, ref.section)
            if span:
                return estimate_tokens(doc.text[span[0]:span[1]])
        return doc.tokens

    # -- references ------------------------------------------------------------------------
    def resolve(self, raw: str, origin: str) -> Ref | None:
        parts = raw.strip().strip("<>").split()
        raw = parts[0] if parts else ""
        if not raw or "://" in raw or raw.startswith(("mailto:", "#", "$", "~")):
            return None
        target, _, anchor = raw.partition("#")
        target = target.rstrip(".,:;")
        if not target or any(ch in target for ch in "*{}<>|"):
            return None
        if Path(target).suffix.lower() not in DOC_SUFFIXES:
            return None
        base = (self.root / origin).parent
        candidates = [base / target]
        for ancestor in [base, *base.parents]:
            if ancestor == self.root.parent or not str(ancestor).startswith(str(self.root)):
                break
            if (ancestor / "SKILL.md").is_file() or (ancestor / "AGENTS.md").is_file():
                candidates.append(ancestor / target)
        candidates.append(self.root / target)
        for candidate in candidates:
            try:
                resolved = candidate.resolve()
                rel = resolved.relative_to(self.root.resolve()).as_posix()
            except (OSError, ValueError):
                continue
            if resolved.is_file():
                return Ref(rel, anchor.replace("-", " ") if anchor else "")
        name = Path(target).name
        matches = self.basenames.get(name, [])
        if "/" not in target and len(matches) == 1:
            return Ref(matches[0], anchor.replace("-", " ") if anchor else "")
        if "/" in target and target.endswith(".md") and \
                Path(target).stem.upper() not in PLACEHOLDER_NAMES:
            self.broken.setdefault(origin, set()).add(target)
        return None

    def doc_section(self, stem: str, heading: str) -> Ref | None:
        rel = self.stems.get(stem.upper())
        if rel is None:
            return None
        return Ref(rel, heading.strip())

    def refs_in(self, text: str, origin: str, macros: dict[str, list[Ref]]) -> list[Ref]:
        found: list[Ref] = []
        for match in LINK.finditer(text):
            ref = self.resolve(match.group(1), origin)
            if ref:
                found.append(ref)
        for match in CODE.finditer(text):
            token = match.group(1).strip()
            if token in macros and not negated_macro_context(text, match.start()):
                found.extend(macros[token])
                continue
            section = DOC_SECTION.fullmatch(token)
            if section:
                ref = self.doc_section(section.group(1), section.group(2))
                if ref:
                    found.append(ref)
                continue
            for part in re.split(r"[\s,]+", token):
                ref = self.resolve(part, origin) if part else None
                if ref:
                    found.append(ref)
        for match in DOC_SECTION.finditer(CODE.sub(" ", text)):
            ref = self.doc_section(match.group(1), match.group(2))
            if ref:
                found.append(ref)
        unique: dict[str, Ref] = {}
        for ref in found:
            unique.setdefault(ref.key, ref)
        return list(unique.values())


def find_section(doc: Doc, heading: str) -> tuple[int, int] | None:
    wanted = heading.strip().lower()
    if wanted in doc.sections:
        return doc.sections[wanted]
    for name, span in doc.sections.items():
        if name.startswith(wanted) or wanted.startswith(name):
            return span
    return None


def frontmatter(text: str) -> tuple[str, dict[str, str]]:
    if not text.startswith("---"):
        return "", {}
    end = text.find("\n---", 3)
    if end < 0:
        return "", {}
    block = text[3:end]
    values: dict[str, str] = {}
    key = None
    for line in block.splitlines():
        match = re.match(r"^([A-Za-z_][\w-]*):\s*(.*)$", line)
        if match:
            key = match.group(1)
            values[key] = match.group(2).strip().strip("'\"").lstrip(">-|").strip()
        elif key and line.startswith(" "):
            values[key] = (values[key] + " " + line.strip()).strip()
    return block, values


# -- discovery --------------------------------------------------------------------------------

def find_projects(target: Path) -> list[Path]:
    def is_project(path: Path) -> bool:
        return any((path / marker).exists() for marker in PROJECT_MARKERS)

    if is_project(target):
        return [target]
    found: list[Path] = []
    for child in sorted(target.iterdir()):
        if child.is_dir() and child.name not in SKIP_DIRS and not child.name.startswith("."):
            if is_project(child):
                found.append(child)
            else:
                found.extend(sub for sub in sorted(child.iterdir())
                             if sub.is_dir() and sub.name not in SKIP_DIRS and is_project(sub))
    return found


def skill_dirs(project: Project, roots: list[str], recursive: bool = False) -> list[str]:
    out: list[str] = []
    for root in roots:
        base = project.root / root
        if not base.is_dir():
            continue
        if recursive:
            out.extend(path.relative_to(project.root).as_posix()
                       for path in sorted(base.rglob("SKILL.md")) if path.is_file())
            continue
        for child in sorted(base.iterdir()):
            if (child / "SKILL.md").is_file():
                out.append(f"{root}/{child.name}/SKILL.md")
    return out


def agent_files(project: Project, root: str | None) -> list[str]:
    if not root or not (project.root / root).is_dir():
        return []
    return [p.relative_to(project.root).as_posix()
            for p in sorted((project.root / root).rglob("*")) if p.suffix in (".md", ".toml")]


def expand_imports(project: Project, rel: str, seen: set[str], depth: int = 0) -> list[str]:
    """Claude Code and Gemini CLI `@path` imports, at most four hops."""
    doc = project.doc(rel)
    if doc is None or depth > 4:
        return []
    out: list[str] = []
    fence = False
    for line in doc.text.splitlines():
        if line.lstrip().startswith("```"):
            fence = not fence
        if fence:
            continue
        for match in IMPORT.finditer(CODE.sub(" ", line)):
            ref = project.resolve(match.group(1), rel)
            if ref and ref.rel not in seen:
                seen.add(ref.rel)
                out.append(ref.rel)
                out.extend(expand_imports(project, ref.rel, seen, depth + 1))
    return out


def rule_activation(meta: dict[str, str], scheme: str) -> tuple[str, str]:
    """Classify a rule file from its frontmatter under the host's documented scheme."""
    trigger = meta.get("trigger", "").strip().lower().replace("-", "_")
    always_apply = meta.get("alwaysApply", "").lower() == "true"
    scoped = bool(meta.get("paths") or meta.get("globs") or meta.get("applyTo"))
    description = meta.get("description", "")
    if scheme == "trigger":
        if not trigger:
            return "always", "no trigger frontmatter - always on"
        if trigger == "always_on":
            return "always", "trigger: always_on"
        if trigger in ("model_decision", "agent", "agent_decided"):
            return "model-decision", f"trigger: {trigger} - description shown, body on demand"
        if trigger == "glob":
            return "glob", "trigger: glob - body loads for matching files"
        if trigger == "manual":
            return "manual", "trigger: manual - body loads only when invoked"
        return "manual", f"trigger: {trigger} - unrecognized, treated as manual"
    if scheme == "cursor":
        if always_apply:
            return "always", "alwaysApply: true"
        if scoped:
            return "glob", "globs or path scope - body loads for matching files"
        if description:
            return "model-decision", "description shown, body on demand"
        return "manual", "no activation metadata - manual only"
    if always_apply or not (trigger or scoped or description):
        return "always", "alwaysApply: true or no activation metadata"
    if trigger == "always_on":
        return "always", "trigger: always_on"
    if trigger == "manual":
        return "manual", "trigger: manual - body loads only when invoked"
    if scoped:
        return "glob", "path-scoped or glob-triggered - body loads for matching files"
    if trigger in ("model_decision", "agent", "agent_decided") or description:
        return "model-decision", "description shown, body on demand"
    return "glob", "path-scoped or glob-triggered - body loads for matching files"


def ambient_for(project: Project, host: str) -> list[dict]:
    spec = HOSTS[host]
    items: list[dict] = []
    seen: set[str] = set()
    files = [f for f in spec.get("files", []) if (project.root / f).is_file()]
    if spec.get("first_only") and files:
        files = files[:1]
    if host == "claude" and not files:
        files = [f for f in spec.get("fallback", []) if (project.root / f).is_file()]
    for rel in files:
        seen.add(rel)
        items.append({"file": rel, "kind": "instructions", "tokens": project.cost(Ref(rel)),
                      "evidence": "host-documented always-on project instructions"})
        if spec.get("imports"):
            for imported in expand_imports(project, rel, seen):
                items.append({"file": imported, "kind": "import",
                              "tokens": project.cost(Ref(imported)),
                              "evidence": f"@path import of {rel}"})
    # User-global rule files are outside this project-local trace boundary.
    rule_sets = spec.get("rule_sets")
    if rule_sets is None and spec.get("rules"):
        rule_sets = [{"root": spec["rules"], "scheme": spec.get("rule_scheme", "legacy"),
                      "exts": spec.get("rule_exts", (".md", ".mdc"))}]
    for rule_set in rule_sets or []:
        root = rule_set["root"]
        if not (project.root / root).is_dir():
            continue
        exts = tuple(rule_set.get("exts", (".md", ".mdc")))
        for path in sorted((project.root / root).rglob("*")):
            if not path.is_file() or path.suffix not in exts:
                continue
            rel = path.relative_to(project.root).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            _, meta = frontmatter(text)
            activation, evidence = rule_activation(meta, rule_set.get("scheme", "legacy"))
            full_tokens = project.cost(Ref(rel))
            if activation == "always":
                kind, tokens, deferred = "rule", full_tokens, 0
            elif activation == "model-decision":
                kind = "rule-description"
                tokens = estimate_tokens(meta.get("description", ""))
                deferred = full_tokens
            elif activation == "glob":
                kind, tokens, deferred = "conditional-rule", 0, full_tokens
            else:
                kind, tokens, deferred = "manual-rule", 0, full_tokens
            items.append({"file": rel, "kind": kind, "tokens": tokens,
                          "deferred_tokens": deferred, "activation": activation,
                          "evidence": evidence})
    skills = skill_dirs(project, list(spec.get("skills", [])))
    for rel in skill_dirs(project, list(spec.get("skills_recursive", [])), recursive=True):
        if rel not in skills:
            skills.append(rel)
    if spec.get("root_skill") and (project.root / "SKILL.md").is_file() and "SKILL.md" not in skills:
        skills.insert(0, "SKILL.md")
    for rel in skills:
        block, meta = frontmatter(project.doc(rel).text if project.doc(rel) else "")
        listing = (meta.get("name", "") + " " + meta.get("description", ""))[:1536]
        items.append({"file": rel, "kind": "skill-metadata", "tokens": estimate_tokens(listing),
                      "evidence": "progressive disclosure - name and description only"})
    for rel in agent_files(project, spec.get("agents")):
        doc = project.doc(rel)
        _, meta = frontmatter(doc.text if doc else "")
        desc = meta.get("description", "")
        if not desc and doc:
            match = re.search(r'description\s*=\s*"([^"]*)"', doc.text)
            desc = match.group(1) if match else ""
        items.append({"file": rel, "kind": "agent-metadata",
                      "tokens": estimate_tokens(meta.get("name", "") + " " + desc),
                      "evidence": "agent metadata - name and description only"})
    limit = spec.get("limit")
    if limit:
        budget = limit // 4
        running = 0
        for item in items:
            if item["kind"] in ("instructions", "import"):
                running += item["tokens"]
                if running > budget:
                    item["truncated"] = True
    return items


# -- operations -------------------------------------------------------------------------------

def table_blocks(text: str):
    """Yield (heading, header cells, rows) for each Markdown table."""
    heading = ""
    lines = text.splitlines()
    index = 0
    while index < len(lines):
        match = HEADING.match(lines[index])
        if match:
            heading = match.group(2).strip()
        if TABLE_ROW.match(lines[index]) and index + 1 < len(lines) and \
                SEPARATOR.match(lines[index + 1]):
            header = split_row(lines[index])
            rows = []
            index += 2
            while index < len(lines) and TABLE_ROW.match(lines[index]):
                rows.append(split_row(lines[index]))
                index += 1
            yield heading, header, rows
            continue
        index += 1


def split_row(line: str) -> list[str]:
    cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
    return [cell.strip() for cell in cells]


def negated_macro_context(text: str, start: int) -> bool:
    """Whether a macro token sits in the negative part of its local clause."""
    window = text[max(0, start - 120):start].lower()
    boundary = max(window.rfind("."), window.rfind("\n"), window.rfind(";"), window.rfind("("),
                   window.rfind(","))
    clause = window[boundary + 1:]
    return re.search(r"\b(?:without|excluding|except|minus)\b", clause) is not None


def plain(cell: str) -> str:
    cell = LINK.sub(lambda m: m.group(0).split("](")[0].lstrip("["), cell)
    return re.sub(r"\s+", " ", cell.replace("`", "").replace("**", "")).strip()


def parse_macros(project: Project, rels: list[str]) -> dict[str, list[Ref]]:
    macros: dict[str, list[Ref]] = {}
    for rel in rels:
        doc = project.doc(rel)
        if doc is None:
            continue
        for match in MACRO_DEF.finditer(doc.text):
            refs = project.refs_in(match.group(2), rel, {})
            if refs:
                macros[match.group(1)] = refs
    return macros


def operations(project: Project, routers: list[str], macros: dict[str, list[Ref]]) -> list[dict]:
    ops: list[dict] = []
    project.tables_seen = getattr(project, "tables_seen", 0)
    for rel in routers:
        doc = project.doc(rel)
        if doc is None:
            continue
        for heading, header, rows in table_blocks(doc.text):
            if not header or not OP_HEADER.search(header[0]):
                continue
            project.tables_seen += 1
            verify_cols = {i for i, h in enumerate(header) if re.search(r"verify|check|test", h, re.I)}
            for row in rows:
                if not row or not plain(row[0]) or plain(row[0]) in ("-",):
                    continue
                read_text = " | ".join(c for i, c in enumerate(row[1:], 1) if i not in verify_cols)
                macro_refs = [r for t in CODE.findall(read_text) if t.strip() in macros
                              for r in macros[t.strip()]]
                direct = project.refs_in(CODE.sub(lambda m: "" if m.group(1).strip() in macros
                                                  else m.group(0), read_text), rel, macros)
                refs = macro_refs + narrow_to_sections(project, direct, plain(read_text))
                for token in CODE.findall(row[0]):
                    if token.strip() in macros:
                        refs.extend(macros[token.strip()])
                macro_tokens = [t for t in CODE.findall(read_text) if t.strip() in macros]
                commands = [plain(row[i]) for i in sorted(verify_cols) if i < len(row)]
                expanded = expand_placeholders(project, read_text)
                if expanded:
                    for title, ref in expanded:
                        ops.append({"name": f"{plain(row[0])[:50]}: {title}", "source": rel,
                                    "table": heading, "refs": dedupe(refs + [ref]),
                                    "checks": [c for c in commands if c], "kind": "expanded"})
                    continue
                if not refs and not macro_tokens:
                    continue
                ops.append({"name": plain(row[0])[:90], "source": rel, "table": heading,
                            "refs": dedupe(refs), "checks": [c for c in commands if c],
                            "kind": "routing"})
    return ops


PLACEHOLDER_SECTION = re.compile(r"\b([A-Z][A-Z0-9_-]{2,})#<[^>]+>")


def expand_placeholders(project: Project, text: str) -> list[tuple[str, Ref]]:
    """`DOC#<phrase>` names one operation per second-level heading of DOC."""
    out: list[tuple[str, Ref]] = []
    for match in PLACEHOLDER_SECTION.finditer(text):
        rel = project.stems.get(match.group(1).upper())
        doc = project.doc(rel) if rel else None
        if doc is None:
            continue
        for line in doc.text.splitlines():
            heading = HEADING.match(line)
            if heading and len(heading.group(1)) == 2:
                out.append((heading.group(2).strip(), Ref(rel, heading.group(2).strip())))
    return out


IMPERATIVE = re.compile(r"^\s*(?:[-*]\s+|\d+\.\s+)?(?:read|load|follow|open|consult)\b", re.I)


def imperative_reads(project: Project, rel: str, macros: dict[str, list[Ref]]) -> list[Ref]:
    """Refs on body lines that tell the agent to read, load, or follow a file."""
    doc = project.doc(rel)
    if doc is None:
        return []
    refs: list[Ref] = []
    for line in doc.text.splitlines():
        if IMPERATIVE.match(line):
            refs.extend(project.refs_in(line, rel, macros))
    return [r for r in refs if r.rel != rel]


def canonical_skill(project: Project, rel: str) -> str:
    """Follow a thin adapter SKILL.md to the canonical SKILL.md it names."""
    doc = project.doc(rel)
    if doc is None:
        return rel
    body = doc.text.split("\n---", 1)[-1] if doc.text.startswith("---") else doc.text
    if len(body.encode("utf-8")) > 1500:
        return rel
    for ref in project.refs_in(body, rel, {}):
        if ref.rel.endswith("SKILL.md") and ref.rel != rel:
            return ref.rel
    return rel


def narrow_to_sections(project: Project, refs: list[Ref], row: str) -> list[Ref]:
    """Price a section, not the file, when the row names one of the file's headings."""
    lowered = row.lower()
    out: list[Ref] = []
    for ref in refs:
        doc = project.doc(ref.rel)
        if ref.section or doc is None or doc.tokens < 2000:
            out.append(ref)
            continue
        named = [h for h in doc.sections if len(h) >= 6 and h in lowered]
        out.extend(Ref(ref.rel, h) for h in named) if named else out.append(ref)
    return out


def dedupe(refs: list[Ref]) -> list[Ref]:
    """Drop repeats, and sections of a file the same path already reads whole."""
    whole = {ref.rel for ref in refs if not ref.section}
    out: dict[str, Ref] = {}
    for ref in refs:
        if ref.section and ref.rel in whole:
            continue
        out.setdefault(ref.key.lower(), ref)
    return list(out.values())


def trace(project: Project, op: dict, ambient_files: set[str], depth: int,
          macros: dict[str, list[Ref]]) -> dict:
    required: list[dict] = []
    seen = set(ambient_files)
    for ref in op["refs"]:
        if ref.key in seen or ref.rel in ambient_files:
            continue
        seen.add(ref.key)
        required.append({"ref": ref.key, "tokens": project.cost(ref)})
    router = op.get("router")
    frontier = [ref for ref in op["refs"] if ref.rel != router]
    possible: list[dict] = []
    for _ in range(max(depth - 1, 0)):
        nxt: list[Ref] = []
        for ref in frontier:
            doc = project.doc(ref.rel)
            if doc is None:
                continue
            text = doc.text
            if ref.section:
                span = find_section(doc, ref.section)
                text = text[span[0]:span[1]] if span else ""
            for child in project.refs_in(text, ref.rel, macros):
                if Path(child.rel).suffix.lower() not in PROSE_SUFFIXES:
                    continue
                if child.key in seen or child.rel in ambient_files or \
                        any(child.rel == r.rel and not r.section for r in op["refs"]):
                    continue
                seen.add(child.key)
                possible.append({"ref": child.key, "tokens": project.cost(child), "via": ref.key})
                nxt.append(child)
        frontier = nxt
    return {"required": required, "possible": possible,
            "required_tokens": sum(r["tokens"] for r in required),
            "possible_tokens": sum(p["tokens"] for p in possible)}



def control_plane(root: Path) -> dict:
    """Record verification-control presence evidence without judging correctness."""
    def rel(paths: list[Path]) -> list[str]:
        return [p.relative_to(root).as_posix() for p in paths]
    runners = [p for name in ("tools/verify.py", "scripts/verify.py", "verify.py")
               if (p := root / name).is_file()]
    ci = sorted((root / ".github" / "workflows").glob("*.y*ml")) if (root / ".github" / "workflows").is_dir() else []
    hooks = [p for name in (".devin/hooks.v1.json", ".claude/settings.json") if (p := root / name).is_file()]
    permissions = [p for name in (".devin/config.json", ".devin/config.local.json", ".claude/settings.json")
                   if (p := root / name).is_file()]
    evals = sorted(p for p in (root / "evals").rglob("*") if p.is_file()) if (root / "evals").is_dir() else []
    text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in runners)
    lanes = [lane for lane in ("quick", "standard", "full") if lane in text]
    return {
        "verification_runner": rel(runners),
        "lanes": lanes,
        "lock": bool(re.search(r"flock|lockfile|\.lock\b", text)),
        "process_cleanup": bool(re.search(r"killpg|start_new_session|process group", text)),
        "ci": rel(ci), "hooks": rel(hooks), "permissions": rel(permissions), "evals": rel(evals),
        "note": "presence evidence only - not proof of correct use",
    }

# -- analysis -------------------------------------------------------------------------------

def analyze(target: Path, hosts: list[str], depth: int) -> dict:
    projects = []
    for root in find_projects(target):
        project = Project(root, target)
        ambient = {host: ambient_for(project, host) for host in hosts}
        ambient = {h: items for h, items in ambient.items() if items}
        routers = sorted({i["file"] for items in ambient.values() for i in items
                          if i["kind"] in ("instructions", "import", "rule")})
        skills = sorted({i["file"] for items in ambient.values() for i in items
                         if i["kind"] == "skill-metadata"})
        if (project.root / "SKILL.md").is_file() and "SKILL.md" not in skills:
            skills.insert(0, "SKILL.md")
        macros = parse_macros(project, routers)
        ops = operations(project, routers, macros)
        seen_canonical: set[str] = set()
        for skill in skills:
            name = skill.rsplit("/", 2)[-2] if "/" in skill else project.name
            canonical = canonical_skill(project, skill)
            if canonical in seen_canonical:
                continue
            seen_canonical.add(canonical)
            entry = [Ref(skill)] + ([Ref(canonical)] if canonical != skill else [])
            steps = imperative_reads(project, canonical, macros)
            ops.append({"name": f"use {name}", "source": skill, "table": "activation",
                        "refs": dedupe(entry + steps), "checks": [], "router": canonical,
                        "kind": "activation"})
            for op in operations(project, [canonical], macros):
                op["name"] = f"{name}: {op['name']}"
                op["refs"] = entry + [r for r in op["refs"] if r.rel != canonical]
                op["router"] = canonical
                op["kind"] = "skill-route"
                ops.append(op)
        primary = next(iter(ambient), None)
        ambient_set = {i["file"] for i in ambient.get(primary, [])
                       if i["kind"] in ("instructions", "import", "rule")} if primary else set()
        ambient_tokens = {h: sum(i["tokens"] for i in items) for h, items in ambient.items()}
        for op in ops:
            op["path"] = trace(project, op, ambient_set, depth, macros)
            base = ambient_tokens.get(primary, 0)
            op["min_tokens"] = base + op["path"]["required_tokens"]
            op["max_tokens"] = op["min_tokens"] + op["path"]["possible_tokens"]
            op["refs"] = [r.key for r in op["refs"]]
        usage: dict[str, int] = {}
        for op in ops:
            for item in op["path"]["required"]:
                usage[item["ref"].split("#")[0]] = usage.get(item["ref"].split("#")[0], 0) + 1
        all_md = sorted(p.relative_to(project.root).as_posix() for p in project._walk(project.root))
        reachable = set(usage) | ambient_set | {p["ref"].split("#")[0] for op in ops
                                                 for p in op["path"]["possible"]}
        per_dir: dict[str, int] = {}
        for m in all_md:
            parts = m.split("/")
            if len(parts) > 2:
                per_dir["/".join(parts[:2])] = per_dir.get("/".join(parts[:2]), 0) + 1
        archives = sorted(d for d, n in per_dir.items() if d.startswith("docs/") and n > 40)
        docs_dir = [m for m in all_md if m.startswith("docs/") and m not in reachable
                    and not any(m.startswith(a + "/") for a in archives)]
        projects.append({
            "name": project.name, "root": project.rel_root, "primary_host": primary,
            "ambient": ambient, "ambient_tokens": ambient_tokens,
            "skills": skills, "macros": {k: [r.key for r in v] for k, v in macros.items()},
            "operations": ops, "usage": dict(sorted(usage.items(), key=lambda kv: -kv[1])),
            "documents": {rel: {"tokens": d.tokens, "lines": d.lines}
                          for rel, d in sorted(project.docs.items())},
            "unreached_docs": docs_dir,
            "record_archives": {a: per_dir[a] for a in archives},
            "broken": {k: sorted(v) for k, v in project.broken.items()},
            "markdown_files": len(all_md),
            "routing_tables": getattr(project, "tables_seen", 0),
            "routers": routers,
            "control_plane": control_plane(project.root),
            "markdown_tokens": sum((project.doc(m).tokens if project.doc(m) else 0)
                                   for m in all_md),
        })
        projects[-1]["findings"] = findings(projects[-1])
    return {"target": target.name, "generated": _dt.datetime.now().strftime("%Y-%m-%d %H:%M"),
            "hosts": hosts, "depth": depth, "budgets": BUDGETS,
            "estimator": "~4 characters per token for ASCII text and ~2 for other characters, "
                         "reported within -20% to +35%",
            "projects": projects}


ADVICE = {
    "ambient-budget": "Move detail out of always-loaded files into routed documents - keep the "
                      "ambient file a router.",
    "host-limit": "Split the file or move sections into nested files - the host drops content "
                  "past its limit.",
    "skill-body": "Move catalogs and examples from SKILL.md into references loaded on demand.",
    "claude-md": "Trim CLAUDE.md below 200 lines - move workflow detail into skills or "
                 "path-scoped rules.",
    "heavy-path": "Route to a section (`DOC#Heading`) or a smaller extract instead of the whole "
                  "file.",
    "wide-fanout": "State when each pointed-to document applies, and keep large files out of "
                   "always-read sections.",
    "broken-ref": "Fix or remove the reference.",
    "cold-docs": "Index, archive, or retire documents no route reaches.",
    "hot-doc": "Keep this document lean - every listed operation pays for it.",
    "verification-lanes": "Split verification into a fast iteration lane and heavier completion lanes.",
}
SEVERITY_ORDER = {"high": 0, "medium": 1, "low": 2, "info": 3}
SEVERITY_ICON = {"high": "\u25b2", "medium": "\u25c6", "low": "\u25cf", "info": "\u25cb"}


def findings(p: dict) -> list[dict]:
    out = raw_findings(p)
    for f in out:
        f.setdefault("advice", ADVICE.get(f["kind"], ""))
        f.setdefault("saving", None)
    return sorted(out, key=lambda f: SEVERITY_ORDER.get(f["severity"], 9))


def raw_findings(p: dict) -> list[dict]:
    out: list[dict] = []
    for host, tokens in p["ambient_tokens"].items():
        if tokens > BUDGETS["ambient"]:
            out.append({"severity": "high", "kind": "ambient-budget",
                        "text": f"{host} ambient intake ~{tokens:,} tokens exceeds "
                                f"{BUDGETS['ambient']:,} before any task starts",
                        "saving": tokens - BUDGETS["ambient"]})
        for item in p["ambient"][host]:
            if item.get("truncated"):
                out.append({"severity": "high", "kind": "host-limit",
                            "text": f"{host} truncates {item['file']} past its byte limit"})
    for rel, info in p["documents"].items():
        name = rel.rsplit("/", 1)[-1]
        if name == "SKILL.md" and (info["tokens"] > BUDGETS["skill_body"]
                                   or info["lines"] > BUDGETS["skill_lines"]):
            out.append({"severity": "medium", "kind": "skill-body",
                        "text": f"{rel} is {info['lines']} lines / ~{info['tokens']:,} tokens, "
                                f"above the 500-line / 5,000-token skill guidance"})
        if name == "CLAUDE.md" and info["lines"] > BUDGETS["claude_md_lines"]:
            out.append({"severity": "medium", "kind": "claude-md",
                        "text": f"{rel} is {info['lines']} lines, above the 200-line guidance"})
    heavy = [op for op in p["operations"] if op["min_tokens"] > BUDGETS["path"]]
    for op in sorted(heavy, key=lambda o: -o["min_tokens"])[:5]:
        big = max(op["path"]["required"], key=lambda r: r["tokens"], default=None)
        out.append({"severity": "high", "kind": "heavy-path",
                    "text": f"'{op['name']}' requires ~{op['min_tokens']:,} tokens"
                            + (f", mostly {big['ref']} (~{big['tokens']:,})" if big else ""),
                    "saving": big["tokens"] if big and "#" not in big["ref"] else None})
    wide = [op for op in p["operations"] if op["path"]["possible_tokens"] > 4 * BUDGETS["path"]]
    for op in sorted(wide, key=lambda o: -o["path"]["possible_tokens"])[:3]:
        out.append({"severity": "low", "kind": "wide-fanout", "saving": None,
                    "text": f"'{op['name']}' points to {len(op['path']['possible'])} conditional "
                            f"reads (~{op['path']['possible_tokens']:,}) - keep their load "
                            f"conditions explicit"})
    for origin, targets in p["broken"].items():
        out.append({"severity": "low", "kind": "broken-ref",
                    "text": f"{origin} names missing {', '.join(targets[:4])}"})
    if p["unreached_docs"]:
        out.append({"severity": "low", "kind": "cold-docs",
                    "text": f"{len(p['unreached_docs'])} docs/ file(s) no traced path reaches"})
    control = p.get("control_plane", {})
    if control.get("verification_runner") and len(control.get("lanes", [])) < 2:
        out.append({"severity": "medium", "kind": "verification-lanes", "saving": None,
                    "text": "verification runner lacks a measured quick/standard/full lane split"})
    hot = [(rel, n) for rel, n in p["usage"].items() if n >= 5]
    for rel, n in hot[:3]:
        out.append({"severity": "info", "kind": "hot-doc",
                    "text": f"{rel} is required by {n} operations - keep it lean"})
    return out


# -- report model -----------------------------------------------------------------------------

def k(tokens: int) -> str:
    return f"{tokens / 1000:.1f}k" if tokens >= 1000 else str(tokens)


def node_id(text: str, index: int) -> str:
    return f"n{index}_" + re.sub(r"[^A-Za-z0-9]", "", text)[:14]


def label(text: str) -> str:
    return text.replace('"', "'").replace("[", "(").replace("]", ")")


LABEL_CAP = 26

# Uniform metrics for every diagram: one block size, one gap, one font.
BLOCK_W, BLOCK_H, GAP_X, GAP_Y, PAD = 188, 46, 28, 30, 16
TONES = ("ambient", "host", "file", "required", "conditional", "head", "more")


def short(text: str, cap: int = LABEL_CAP) -> str:
    """One-line label of at most `cap` characters, keeping the informative tail."""
    text = text.replace('"', "'")
    if "#" in text and " " not in text.split("#")[0]:
        path, _, heading = text.partition("#")
        text = f"{Path(path).stem} § {heading}"
    if "/" in text and " " not in text:
        head, _, tail = text.rpartition("/")
        if tail in GENERIC_NAMES and head:
            tail = f"{head.rsplit('/', 1)[-1]}/{tail}"
        text = tail if len(tail) >= 6 else text
    if len(text) <= cap:
        return text
    return text[:cap - 1].rstrip() + "…"


def node(nid: str, title: str, tone: str, col: int, row: int, tokens: int | None = None,
         sub: str | None = None, full: str | None = None) -> dict:
    return {"id": nid, "title": short(title), "full": full or title, "tone": tone,
            "col": col, "row": row,
            "sub": sub if sub is not None else (f"~{k(tokens)} tokens" if tokens is not None else "")}


def chain_diagram(op: dict, ambient_tokens: int, cap: int) -> dict:
    """One column read path: ambient, required reads, aggregated conditional reads."""
    steps = op["path"]["required"]
    room = cap - 1 - (1 if op["path"]["possible"] else 0)
    shown = steps[:room - 1] if len(steps) > room else steps
    nodes = [node("a", "Ambient intake", "ambient", 0, 0, ambient_tokens)]
    for index, step in enumerate(shown):
        nodes.append(node(f"r{index}", step["ref"], "required", 0, len(nodes), step["tokens"],
                          full=step["ref"]))
    rest = steps[len(shown):]
    if rest:
        nodes.append(node("more", f"+{len(rest)} more required", "more", 0, len(nodes),
                          sum(x["tokens"] for x in rest)))
    edges = [{"a": x["id"], "b": y["id"], "dashed": False} for x, y in zip(nodes, nodes[1:])]
    if op["path"]["possible"]:
        nodes.append(node("opt", f"{len(op['path']['possible'])} conditional reads",
                          "conditional", 0, len(nodes), op["path"]["possible_tokens"]))
        edges.append({"a": nodes[-2]["id"], "b": "opt", "dashed": True})
    return {"cols": 1, "rows": len(nodes), "nodes": nodes, "edges": edges, "flow": "down"}


def group_diagrams(groups: list[tuple[str, list[tuple[str, int]]]], rows: int, cols: int):
    """Grids of at most `cols` columns and `rows` blocks: a header row, then the items."""
    diagrams = []
    for start in range(0, len(groups), cols):
        chunk = groups[start:start + cols]
        nodes = []
        height = 0
        for gi, (title, items) in enumerate(chunk):
            name, _, total = title.rpartition(" ~")
            nodes.append(node(f"h{gi}", name or title, "head", gi, 0,
                              sub=f"~{total} tokens" if total else ""))
            shown = items[:rows - 2] if len(items) > rows - 1 else items
            for r, (item, tokens) in enumerate(shown, 1):
                nodes.append(node(f"c{gi}_{r}", item, "file", gi, r, tokens, full=item))
            hidden = items[len(shown):]
            if hidden:
                nodes.append(node(f"c{gi}_more", f"+{len(hidden)} more", "more", gi,
                                  len(shown) + 1, sum(t for _, t in hidden)))
            height = max(height, len(shown) + 1 + (1 if hidden else 0))
        diagrams.append({"cols": len(chunk), "rows": height, "nodes": nodes, "edges": [],
                         "flow": "none"})
    return diagrams


def context_diagram(p: dict) -> dict:
    """Hosts in the left column, the files they load at session start in the right one."""
    files: list[str] = []
    for items in p["ambient"].values():
        for item in items:
            if item["kind"] in ("instructions", "import", "rule") and item["file"] not in files:
                files.append(item["file"])
    files = files[:8]
    meta = sum(1 for items in p["ambient"].values() for i in items
               if i["kind"] in ("skill-metadata", "agent-metadata"))
    hosts = list(p["ambient"])
    right = [(f"f{i}", rel, "file") for i, rel in enumerate(files)]
    if meta:
        right.append(("meta", f"{meta} skill and agent listings", "more"))
    offset = max(0, (len(hosts) - len(right)) // 2)
    nodes = [node(f"h{r}", host, "host", 0, r, p["ambient_tokens"][host])
             for r, host in enumerate(hosts)]
    lead = max(0, (len(right) - len(hosts)) // 2)
    for n in nodes:
        n["row"] += lead
    for r, (nid, title, tone) in enumerate(right):
        nodes.append(node(nid, title, tone, 2, r + offset,
                          sub="always loaded" if tone == "file" else "listing only",
                          full=title))
    edges = []
    for hi, host in enumerate(hosts):
        linked = set()
        for item in p["ambient"][host]:
            if item["file"] in files and item["file"] not in linked:
                linked.add(item["file"])
                edges.append({"a": f"h{hi}", "b": f"f{files.index(item['file'])}",
                              "dashed": False})
        if meta and any(i["kind"] in ("skill-metadata", "agent-metadata")
                        for i in p["ambient"][host]):
            edges.append({"a": f"h{hi}", "b": "meta", "dashed": True})
    rows = max(n["row"] for n in nodes) + 1
    return {"cols": 3, "rows": rows, "nodes": nodes, "edges": edges, "flow": "right"}


_DIAGRAMS = [0]


def diagram_svg(model: dict, caption: str) -> str:
    """Inline SVG with uniform block metrics, soft corners, and pastel tone classes."""
    _DIAGRAMS[0] += 1
    pid = f"dg{_DIAGRAMS[0]}"
    width = PAD * 2 + model["cols"] * BLOCK_W + (model["cols"] - 1) * GAP_X
    height = PAD * 2 + model["rows"] * BLOCK_H + (model["rows"] - 1) * GAP_Y
    pos = {n["id"]: (PAD + n["col"] * (BLOCK_W + GAP_X), PAD + n["row"] * (BLOCK_H + GAP_Y))
           for n in model["nodes"]}
    parts = [f'<svg class="dg" viewBox="0 0 {width} {height}" width="{width}" height="{height}" '
             f'role="img" aria-labelledby="{pid}-t {pid}-d">',
             f'<title id="{pid}-t">{html.escape(caption)}</title>',
             f'<desc id="{pid}-d">{html.escape(", ".join(n["full"] for n in model["nodes"]))}'
             f'</desc>']
    for edge in model["edges"]:
        ax, ay = pos[edge["a"]]
        bx, by = pos[edge["b"]]
        if model["flow"] == "right":
            x1, y1, x2, y2 = ax + BLOCK_W, ay + BLOCK_H / 2, bx - 6, by + BLOCK_H / 2
            bend = (x2 - x1) / 2
            d = f"M{x1:.0f},{y1:.0f} C{x1 + bend:.0f},{y1:.0f} {x2 - bend:.0f},{y2:.0f} {x2:.0f},{y2:.0f}"
        else:
            x1, y1, x2, y2 = ax + BLOCK_W / 2, ay + BLOCK_H, bx + BLOCK_W / 2, by - 6
            d = f"M{x1:.0f},{y1:.0f} L{x2:.0f},{y2:.0f}"
        dash = " dg-dashed" if edge["dashed"] else ""
        parts.append(f'<path class="dg-edge{dash}" d="{d}" marker-end="url(#{pid}-arrow)"/>')
    for n in model["nodes"]:
        x, y = pos[n["id"]]
        title_y = y + (BLOCK_H / 2 - 4 if n["sub"] else BLOCK_H / 2 + 4)
        parts.append(f'<g class="dg-node dg-{n["tone"]}"><title>{html.escape(n["full"])}</title>'
                     f'<rect x="{x}" y="{y}" width="{BLOCK_W}" height="{BLOCK_H}" rx="6" ry="6"/>'
                     f'<text class="dg-title" x="{x + BLOCK_W / 2:.0f}" y="{title_y:.0f}">'
                     f'{html.escape(n["title"])}</text>')
        if n["sub"]:
            parts.append(f'<text class="dg-sub" x="{x + BLOCK_W / 2:.0f}" y="{y + BLOCK_H / 2 + 12:.0f}">'
                         f'{html.escape(n["sub"])}</text>')
        parts.append("</g>")
    parts.insert(3, f'<defs><marker id="{pid}-arrow" viewBox="0 0 10 10" refX="8" refY="5" '
                    f'markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
                    f'<path class="dg-head" d="M0,0 L10,5 L0,10 z"/></marker></defs>')
    parts.append("</svg>")
    return "".join(parts)


MERMAID_TONES = {
    "ambient": "fill:#dbeafe,stroke:#7aa7e8,color:#1d2733",
    "host": "fill:#ece7fb,stroke:#9b87d9,color:#1d2733",
    "file": "fill:#dcf2ee,stroke:#62b2a6,color:#1d2733",
    "required": "fill:#e2f4e6,stroke:#6cbf84,color:#1d2733",
    "conditional": "fill:#fdf1d8,stroke:#d8a648,color:#1d2733",
    "head": "fill:#e4e9f1,stroke:#8193ab,color:#1d2733",
    "more": "fill:#f1f3f6,stroke:#a9b4c2,color:#5b6b7c",
}


def diagram_mermaid(model: dict) -> list[str]:
    """The same model as a Mermaid block diagram with rounded blocks and pastel classes."""
    _DIAGRAMS[0] += 1
    pid = f"d{_DIAGRAMS[0]}_"
    spaced = model["flow"] != "none"
    grid = {(n["col"], n["row"]): n for n in model["nodes"]}
    lines = ["block-beta", f"  columns {model['cols']}"]
    for row in range(model["rows"]):
        if row and spaced:
            lines.append(f"  space:{model['cols']}")
        for col in range(model["cols"]):
            n = grid.get((col, row))
            if n is None:
                lines.append("  space")
                continue
            text = n["title"] + (f" {n['sub'].replace(' tokens', '')}" if n["sub"].startswith("~")
                                 else "")
            lines.append(f'  {pid}{n["id"]}("{text}")')
    for edge in model["edges"]:
        arrow = "-.->" if edge["dashed"] else "-->"
        lines.append(f"  {pid}{edge['a']} {arrow} {pid}{edge['b']}")
    used = sorted({n["tone"] for n in model["nodes"]})
    for tone in used:
        lines.append(f"  classDef {tone} {MERMAID_TONES[tone]}")
        lines.append("  class " + ",".join(pid + n["id"] for n in model["nodes"]
                                           if n["tone"] == tone) + f" {tone}")
    return lines


def drawn(ops: list[dict], top: int, draw: set[str]) -> list[dict]:
    """The heaviest `top` operations plus every operation of a kind named in `draw`."""
    ranked = sorted(ops, key=lambda o: -o["max_tokens"])
    chosen = ranked[:top]
    for op in ops:
        kind = op.get("kind")
        matched = kind in draw or (kind == "skill-route" and "routing" in draw)
        if matched and op not in chosen:
            chosen.append(op)
    return chosen


def build_sections(model: dict, top: int, draw: set[str] | None = None) -> list[dict]:
    draw = draw or set()
    p_all = model["projects"]
    multi = len(p_all) > 1
    secs: list[dict] = []

    def sec(num, title, desc, blocks):
        secs.append({"num": num, "id": f"s{num}", "title": title, "desc": desc, "blocks": blocks})

    hosts = ", ".join(model["hosts"])
    sec(1, "Introduction and Goals", "What was analyzed and why", [
        ("p", f"This report traces how a coding agent takes in `{model['target']}`: what it loads "
              f"before any task, which operations the instructions offer, and which documents each "
              f"operation reads."),
        ("table", ["Field", "Value"], [
            ["Target", f"`{model['target']}`"],
            ["Projects", str(len(p_all))],
            ["Hosts", hosts],
            ["Trace depth", str(model["depth"])],
            ["Generated", model["generated"]],
        ]),
        ("list", ["Goal 1 - show the ambient intake each host pays every session.",
                  "Goal 2 - list the operations the routing surfaces offer.",
                  "Goal 3 - price each operation's read path, required and conditional.",
                  "Goal 4 - name the paths and documents worth slimming."]),
    ])
    sec(2, "Constraints", "Host limits and estimation rules", [
        ("table", ["Constraint", "Value", "Source"], [
            ["Claude Code imports", "`@path` up to 4 hops, loaded with the importer", "Claude Code memory docs"],
            ["Claude Code AGENTS.md", "read only without a CLAUDE.md, or via `@AGENTS.md`", "Claude Code memory docs"],
            ["CLAUDE.md size", "under 200 lines", "Claude Code memory docs"],
            ["Codex AGENTS.md", "one file per directory, 32 KiB combined", "Codex AGENTS.md docs"],
            ["Skill metadata", "~100 tokens per skill, preloaded", "agentskills.io"],
            ["SKILL.md body", "under 500 lines and 5,000 tokens", "agentskills.io"],
            ["Token estimate", model["estimator"], "heuristic, not a tokenizer"],
        ]),
    ])
    for p in p_all:
        prefix = f"{p['name']} - " if multi else ""
        ctx = context_diagram(p)
        sec_blocks = [("p", f"{prefix}Hosts on the left load the files on the right at session "
                            f"start. Dotted edges are metadata-only listings.")]
        sec_blocks.append(("mermaid", ctx, f"{prefix}Ambient context by host"))
        rows = []
        for host, items in p["ambient"].items():
            for item in items:
                rows.append([host, f"`{item['file']}`", item["kind"],
                             f"~{item['tokens']:,}" + (" (truncated)" if item.get("truncated") else "")])
        sec_blocks.append(("table", ["Host", "File", "Kind", "Tokens"], rows))
        p["_ctx"] = sec_blocks
    sec(3, "Context and Scope", "What each host loads before a task",
        [b for p in p_all for b in p.pop("_ctx")])

    strat = []
    for p in p_all:
        prefix = f"**{p['name']}** - " if multi else ""
        primary = p["primary_host"]
        ops = p["operations"]
        strat.append(("callout",
                      f"{prefix}{len(ops)} operations found in the routing tables. Primary host "
                      f"`{primary}` pays ~{p['ambient_tokens'].get(primary, 0):,} tokens ambient; "
                      f"the median operation then adds "
                      f"~{median([o['path']['required_tokens'] for o in ops]):,} required tokens."))
        if p["macros"]:
            strat.append(("p", "Shared read bundles (macros) expand inside routing rows: " +
                          ", ".join(f"`{m}` -> {len(v)} refs" for m, v in p["macros"].items()) + "."))
    sec(4, "Solution Strategy", "How the instructions route intake", strat)

    blocks5 = []
    for p in p_all:
        prefix = f"{p['name']} - " if multi else ""
        groups: dict[str, list[tuple[str, int]]] = {}
        for rel, info in p["documents"].items():
            top_dir = rel.split("/")[0] if "/" in rel else "(root)"
            groups.setdefault(top_dir, []).append((rel.split("/")[-1] if top_dir != "(root)" else rel,
                                                   info["tokens"]))
        ordered = sorted(groups.items(), key=lambda kv: -sum(t for _, t in kv[1]))
        ordered = [(f"{name} ~{k(sum(t for _, t in items))}",
                    sorted(items, key=lambda it: -it[1])) for name, items in ordered]
        for di, diagram in enumerate(group_diagrams(ordered, rows=10, cols=5)):
            blocks5.append(("mermaid", diagram, f"{prefix}Documents read by traced paths, "
                                                f"part {di + 1}"))
        blocks5.append(("p", f"{prefix}{p['markdown_files']} Markdown files hold "
                             f"~{p['markdown_tokens']:,} tokens; traced paths touch "
                             f"{len(p['documents'])} of them."))
    sec(5, "Building Block View", "Instruction surfaces and their weight", blocks5)

    blocks6 = []
    for p in p_all:
        prefix = f"{p['name']} - " if multi else ""
        base = p["ambient_tokens"].get(p["primary_host"], 0)
        rows = []
        for op in sorted(p["operations"], key=lambda o: -o["max_tokens"]):
            rows.append([op["name"], op.get("kind", "-"), f"`{op['source']}`",
                         f"{len(op['path']['required'])}",
                         f"~{op['min_tokens']:,}", f"~{op['max_tokens']:,}"])
        blocks6.append(("h3", f"{prefix}Operation catalog"))
        blocks6.append(("p", "Min is ambient plus required reads. Max adds every prose document "
                             "the required reads point to - an upper bound, not an expected cost."))
        blocks6.append(("table", ["Operation", "Kind", "Routed from", "Reads", "Min tokens",
                                  "Max tokens"], rows))
        blocks6.append(("bars", [(op["name"], op["min_tokens"], op["max_tokens"])
                                 for op in sorted(p["operations"],
                                                  key=lambda o: -o["max_tokens"])[:top]]))
        for op in drawn(p["operations"], top, draw):
            blocks6.append(("h3", f"{prefix}{op['name']}"))
            blocks6.append(("mermaid", chain_diagram(op, base, cap=10),
                            f"Read path - min ~{op['min_tokens']:,}, max ~{op['max_tokens']:,} tokens"))
            if op["checks"]:
                blocks6.append(("p", "Verification: " + "; ".join(f"`{c}`" for c in op["checks"])))
    sec(6, "Runtime View", "Read path per operation", blocks6)

    host_rows = []
    for p in p_all:
        for host in model["hosts"]:
            items = p["ambient"].get(host)
            host_rows.append([p["name"], host, "yes" if items else "no",
                              f"~{p['ambient_tokens'].get(host, 0):,}",
                              str(sum(1 for i in items or [] if i["kind"] == "skill-metadata"))])
    sec(7, "Deployment View", "Host support matrix", [
        ("table", ["Project", "Host", "Instructions found", "Ambient tokens", "Skills listed"],
         host_rows)])

    concepts = [
        ("list", [
            "**Ambient intake** - paid every session before the first task; the costliest place for detail.",
            "**Imports** - `@path` imports load with their importer and save no context.",
            "**Section references** - `DOC#Heading` reads only one section; the report prices the section, not the file.",
            "**Macros** - a `+name` bundle expands to a fixed read list on every row that names it.",
            "**Progressive disclosure** - skill metadata first, body on activation, resources on demand.",
        ])]
    sec(8, "Cross-cutting Concepts", "Mechanisms shared by many paths", concepts)

    dec = []
    for p in p_all:
        for host, items in p["ambient"].items():
            imports = [i["file"] for i in items if i["kind"] == "import"]
            if imports:
                dec.append(f"{p['name']}: `{host}` imports {', '.join(f'`{f}`' for f in imports)} "
                           f"into its ambient instructions.")
        if p["macros"]:
            dec.append(f"{p['name']}: routing rows share read bundles "
                       f"({', '.join(f'`{m}`' for m in p['macros'])}).")
        if p["skills"]:
            dec.append(f"{p['name']}: {len(p['skills'])} skill(s) defer their bodies until activation.")
    sec(9, "Architecture Decisions", "Intake choices observed in the instructions",
        [("list", dec or ["No explicit intake decisions were detected."])])

    quality = []
    for p in p_all:
        base = p["ambient_tokens"].get(p["primary_host"], 0)
        ops = p["operations"]
        over = sum(1 for o in ops if o["min_tokens"] > BUDGETS["path"])
        quality.append([p["name"], "Ambient intake", f"<= {BUDGETS['ambient']:,}", f"~{base:,}",
                        "pass" if base <= BUDGETS["ambient"] else "over"])
        quality.append([p["name"], "Operation required path", f"<= {BUDGETS['path']:,}",
                        f"{over} of {len(ops)} over", "pass" if not over else "over"])
    sec(10, "Quality Requirements", "Context budgets and how the paths meet them",
        [("table", ["Project", "Scenario", "Budget", "Measured", "Result"], quality)])

    risk_rows = []
    for p in p_all:
        for f in p["findings"]:
            risk_rows.append([p["name"], f["severity"], f["kind"], f["text"]])
        if p["unreached_docs"]:
            risk_rows.append([p["name"], "low", "cold-docs-list",
                              ", ".join(f"`{d}`" for d in p["unreached_docs"][:8]) +
                              (" ..." if len(p["unreached_docs"]) > 8 else "")])
    sec(11, "Risks and Technical Debts", "Findings worth acting on",
        [("table", ["Project", "Severity", "Kind", "Finding"], risk_rows or [["-", "-", "-", "none"]])])

    sec(13, "About This Report", "Agent, method, checks, and sources", about_blocks(model))
    sec(12, "Glossary", "Terms used in this report", [("table", ["Term", "Meaning"], [
        ["Ambient intake", "Context a host loads at session start, before any request"],
        ["Required read", "A file or section an operation's routing row names directly"],
        ["Conditional read", "A file the required reads point to - read when the step applies"],
        ["Min / Max tokens", "Ambient plus required reads / plus every conditional read"],
        ["Hot document", "A document many operations require"],
        ["Cold document", "A docs/ file no traced path reaches"],
    ])])
    return secs


KIND_LABEL = {"instructions": "instructions", "import": "imports", "rule": "rules",
              "rule-description": "rule descriptions", "skill-metadata": "skill listings",
              "agent-metadata": "agent listings"}
LOAD_MODE = {"instructions": "always", "import": "always", "rule": "always",
             "skill-metadata": "listing only", "agent-metadata": "listing only",
             "rule-description": "description always; body on demand",
             "conditional-rule": "on matching path", "manual-rule": "manual only"}


def build_intake(model: dict, top: int, draw: set[str] | None, window: int) -> list[dict]:
    """Dashboard-first report: summary, session start, operations, documents, findings."""
    draw = draw or set()
    secs: list[dict] = []
    multi = len(model["projects"]) > 1

    def sec(title, desc, blocks):
        num = len(secs) + 1
        secs.append({"num": num, "id": f"s{num}", "title": title, "desc": desc, "blocks": blocks})

    summary, start, operations_b, documents, risks = [], [], [], [], []
    for p in model["projects"]:
        prefix = f"{p['name']} - " if multi else ""
        primary = p["primary_host"]
        base = p["ambient_tokens"].get(primary, 0)
        ops = p["operations"]
        required = [o["min_tokens"] for o in ops]
        heaviest = max(ops, key=lambda o: o["min_tokens"], default=None)
        widest = max(ops, key=lambda o: o["max_tokens"], default=None)
        counts = {sev: sum(1 for f in p["findings"] if f["severity"] == sev)
                  for sev in ("high", "medium", "low", "info")}
        routing_rows = sum(1 for o in ops if o.get("kind") in ("routing", "expanded"))
        skills = sum(1 for o in ops if o.get("kind") == "activation")
        summary.append(("kpis", [
            ("Session start", f"~{k(base)}", f"{primary} - {100 * base / window:.1f}% of "
                                              f"{k(window)} window", "accent"),
            ("Operations", str(len(ops)), f"{routing_rows} routing rows, {skills} skills", ""),
            ("Typical operation", f"~{k(median(required))}", "median, ambient + required", ""),
            ("Heaviest operation", f"~{k(heaviest['min_tokens']) if heaviest else 0}",
             short(heaviest["name"], 34) if heaviest else "-", "warn"),
            ("Findings", f"{counts['high']} / {counts['medium']} / {counts['low']}",
             "high / medium / low", "alert" if counts["high"] else ""),
        ]))
        summary.append(("table", ["Phase", "Context in use", "Share of window", "What loads"], [
            ["Before the first request", f"~{base:,}", f"{100 * base / window:.1f}%",
             f"ambient files of `{primary}`"],
            ["Typical operation", f"~{median(required):,}",
             f"{100 * median(required) / window:.1f}%", "plus the row's required reads"],
            ["Heaviest operation", f"~{heaviest['min_tokens']:,}" if heaviest else "-",
             f"{100 * heaviest['min_tokens'] / window:.1f}%" if heaviest else "-",
             heaviest["name"] if heaviest else "-"],
            ["Widest possible path", f"~{widest['max_tokens']:,}" if widest else "-",
             f"{100 * widest['max_tokens'] / window:.1f}%" if widest else "-",
             "every conditional read too - an upper bound"],
        ]))
        top_findings = [f for f in p["findings"] if f["severity"] in ("high", "medium")][:5]
        if top_findings:
            summary.append(("h3", f"{prefix}Top recommendations"))
            summary.append(("findings", top_findings))
        summary.append(("note", f"Token counts are offline estimates ({model['estimator']}). "
                                f"Shares assume a {window:,}-token window."))

        peak = max(p["ambient_tokens"].values(), default=1) or 1
        stack_rows = []
        for host, items in p["ambient"].items():
            parts: dict[str, int] = {}
            for item in items:
                label_name = KIND_LABEL.get(item["kind"])
                if label_name:
                    parts[label_name] = parts.get(label_name, 0) + item["tokens"]
            total = p["ambient_tokens"][host]
            stack_rows.append((host, list(parts.items()), total,
                               f"~{total:,} - {100 * total / window:.1f}% of window"))
        start.append(("p", f"{prefix}What each host loads before the first request. Bars share "
                           f"one scale, so hosts compare directly."))
        start.append(("stack", stack_rows, peak, list(KIND_LABEL.values())))
        start.append(("mermaid", context_diagram(p), f"{prefix}Hosts and the files they load"))
        ranking: dict[str, list] = {}
        for host, items in p["ambient"].items():
            for item in items:
                row = ranking.setdefault(item["file"], [item["file"], item["tokens"],
                                                        LOAD_MODE.get(item["kind"], item["kind"]),
                                                        [], item.get("evidence", ""),
                                                        item.get("deferred_tokens", 0)])
                row[3].append(host)
        rows = []
        for f, t, mode, h, evidence, deferred in sorted(ranking.values(), key=lambda r: -r[1]):
            if deferred:
                evidence = f"{evidence}; full body ~{deferred:,} on demand"
            rows.append([f"`{f}`", f"~{t:,}", f"{100 * t / base:.0f}%" if base else "-", mode,
                         evidence, ", ".join(h)])
        start.append(("details", f"{prefix}Ambient files ranked by tokens ({len(rows)})",
                      [("table", ["File", "Tokens", f"Share of {primary} ambient", "Load mode",
                                  "Evidence", "Hosts"], rows)], False))

        operations_b.append(("p", f"{prefix}Dark bars are the required path (ambient plus the "
                                  f"row's reads). Light bars add every conditional read - an "
                                  f"upper bound, not an expected cost."))
        ranked = sorted(ops, key=lambda o: -o["min_tokens"])
        operations_b.append(("bars", [(o["name"], o["min_tokens"], o["max_tokens"])
                                      for o in ranked[:max(top, 15)]]))
        catalog = [[o["name"], o.get("kind", "-"), f"`{o['source']}`",
                    str(len(o["path"]["required"])), f"~{o['min_tokens']:,}",
                    f"~{o['max_tokens']:,}"] for o in ranked]
        operations_b.append(("details", f"{prefix}Operation catalog ({len(ops)})",
                             [("table", ["Operation", "Kind", "Routed from", "Reads", "Min", "Max"],
                               catalog)], False))
        operations_b.append(("h3", f"{prefix}Read paths"))
        operations_b.append(("p", "Each path runs from session start through the required reads "
                                  "to the conditional reads they point to."))
        for index, op in enumerate(drawn(ops, top, draw)):
            reads = [[f"`{r['ref']}`", f"~{r['tokens']:,}", "required"]
                     for r in op["path"]["required"]]
            reads += [[f"`{r['ref']}`", f"~{r['tokens']:,}", f"conditional via `{r['via']}`"]
                      for r in sorted(op["path"]["possible"], key=lambda x: -x["tokens"])[:12]]
            inner = [("mermaid", chain_diagram(op, base, cap=10),
                      f"read path of {op['name']}, min ~{op['min_tokens']:,} and max "
                      f"~{op['max_tokens']:,} tokens")]
            if reads:
                inner.append(("table", ["Read", "Tokens", "Load"], reads))
            if op["checks"]:
                inner.append(("p", "Verification: " + ", ".join(f"`{c}`" for c in op["checks"]) + "."))
            operations_b.append(("details", f"{op['name']} - ~{k(op['min_tokens'])} required, "
                                            f"~{k(op['max_tokens'])} max", inner, index < 3))

        groups: dict[str, list[tuple[str, int]]] = {}
        for rel, info in p["documents"].items():
            top_dir = rel.split("/")[0] if "/" in rel else "(root)"
            groups.setdefault(top_dir, []).append((rel, info["tokens"]))
        ordered = sorted(groups.items(), key=lambda kv: -sum(t for _, t in kv[1]))
        ordered = [(f"{name} ~{k(sum(t for _, t in items))}",
                    sorted(items, key=lambda it: -it[1])) for name, items in ordered]
        documents.append(("p", f"{prefix}{len(p['documents'])} of {p['markdown_files']} Markdown "
                               f"files (~{p['markdown_tokens']:,} tokens) sit on a traced path."))
        for di, diagram in enumerate(group_diagrams(ordered, rows=10, cols=5)):
            documents.append(("mermaid", diagram, f"{prefix}Documents on traced paths by folder, "
                                                  f"part {di + 1}"))
        hot = [[f"`{rel}`", str(n), f"~{p['documents'].get(rel, {}).get('tokens', 0):,}"]
               for rel, n in list(p["usage"].items())[:12]]
        documents.append(("table", ["Document", "Required by", "Tokens"], hot))
        if p["unreached_docs"] or p.get("record_archives"):
            cold = [("list", [f"`{d}`" for d in p["unreached_docs"][:40]])]
            if p.get("record_archives"):
                cold.insert(0, ("p", "Record archives left out of this list: " + ", ".join(
                    f"`{a}` ({n})" for a, n in p["record_archives"].items()) + "."))
            documents.append(("details", f"{prefix}Documents no route reaches "
                                         f"({len(p['unreached_docs'])})", cold, False))

        risks.append(("findings", p["findings"]))
        risks.append(("note", "Savings are per run and overlap - they do not add up across "
                              "findings."))

    sec("Summary", "Headline numbers and what to fix first", summary)
    sec("Session Start", "What each host loads before a request", start)
    sec("Operations", "Read path and cost of each operation", operations_b)
    sec("Documents", "Which documents the paths read", documents)
    sec("Findings", "Risks with recommendations", risks)
    sec("About This Report", "Agent, method, checks, and sources", about_blocks(model) + [
        ("h3", "Host rules"),
        ("table", ["Host rule", "Value", "Source"], CONSTRAINTS),
        ("h3", "Terms"),
        ("list", ["**Ambient**: loaded before the first request, paid every session.",
                  "**Required read**: a file or section the operation's routing row names.",
                  "**Conditional read**: a prose document a required read points to.",
                  "**Min and max**: ambient plus required reads, then plus every conditional read.",
                  "**Hot and cold document**: required by many operations, reached by none."]),
    ])
    return secs
    sec("Method", "Hosts, limits, and estimation", [
        ("table", ["Setting", "Value"], [
            ["Target", f"`{model['target']}`"], ["Hosts modelled", ", ".join(model["hosts"])],
            ["Trace depth", str(model["depth"])], ["Window assumption", f"{window:,} tokens"],
            ["Estimator", model["estimator"]], ["Generated", model["generated"]]]),
        ("table", ["Host rule", "Value", "Source"], CONSTRAINTS),
        ("list", ["**Ambient** - loaded before the first request, paid every session.",
                  "**Required read** - a file or section the operation's routing row names.",
                  "**Conditional read** - a prose document a required read points to.",
                  "**Min / max** - ambient plus required reads / plus every conditional read.",
                  "**Hot / cold document** - required by many operations / reached by none."]),
    ])
    return secs


AUTHORITATIVE_SOURCES = [
    ("Claude Code - memory and CLAUDE.md loading", "https://code.claude.com/docs/en/memory",
     "Ambient files, `@path` imports four hops deep, AGENTS.md fallback, rules"),
    ("Claude Code - skills", "https://code.claude.com/docs/en/skills",
     "Skill listings preloaded, bodies on activation, the 1,536-character listing cap"),
    ("Claude Code - context window", "https://code.claude.com/docs/en/context-window",
     "Session-start versus working context, the phase framing of the summary"),
    ("Codex - AGENTS.md", "https://learn.chatgpt.com/docs/agent-configuration/agents-md",
     "One file per directory from the root down, 32 KiB combined limit"),
    ("Cursor - rules", "https://cursor.com/docs/context/rules",
     "Project-rule activation matrix, .mdc recognition, description and glob behavior"),
    ("Devin Local - customizations", "https://docs.devin.ai/desktop/devin-local/customizations",
     "Always-on project rules, trigger activation, progressive skill disclosure, skill locations"),
    ("Devin CLI - rules and AGENTS.md", "https://docs.devin.ai/cli/extensibility/rules",
     "Supported rule files, .devin precedence, imported Cursor/Windsurf/Claude rule surfaces"),
    ("Devin CLI - configuration import", "https://docs.devin.ai/cli/reference/configuration/read-config-from",
     "Imported skill directories and provider-specific rule surfaces"),
    ("Devin CLI - stable changelog", "https://docs.devin.ai/cli/changelog/stable",
     "AI_AGENT detection marker and recursive .devin/.windsurf rule discovery"),
    ("Agent Skills specification", "https://agentskills.io/specification",
     "Progressive disclosure levels, 500-line and 5,000-token body guidance"),
    ("OpenAI - what are tokens", "https://help.openai.com/en/articles/4936856-what-are-tokens-and-how-to-count-them",
     "About four characters per token for English text"),
    ("Anthropic - token counting", "https://platform.claude.com/docs/en/build-with-claude/token-counting",
     "Exact counts need the vendor service, newer tokenizers count about 30% more"),
]


def about_blocks(model: dict) -> list:
    """Who generated the report, how it counted, what it checked, and the sources."""
    gen = model.get("generator", {})
    checked = []
    for p in model["projects"]:
        prefix = f"{p['name']}: " if len(model["projects"]) > 1 else ""
        checked += [
            f"{prefix}{p['markdown_files']} Markdown files indexed, "
            f"{len(p['documents'])} of them read on a traced path.",
            f"{prefix}{sum(len(v) for v in p['ambient'].values())} ambient entries across "
            f"{len(p['ambient'])} host(s): {', '.join(p['ambient']) or 'none'}.",
            f"{prefix}{p.get('routing_tables', 0)} routing table(s) in "
            f"{len(p.get('routers', []))} always-loaded file(s), {len(p['operations'])} operations.",
            f"{prefix}{sum(len(v) for v in p['broken'].values())} unresolved reference(s), "
            f"{len(p['unreached_docs'])} document(s) no route reaches.",
        ]
    return [
        ("h3", "Generated by"),
        ("table", ["Field", "Value"], [
            ["Agent", gen.get("agent", "NOT SPECIFIED")],
            ["Model", gen.get("model", "NOT SPECIFIED")],
            ["Tool", f"`{gen.get('tool', 'NOT SPECIFIED')}`"],
            ["Host scope", f"`{gen.get('host_scope', 'NOT SPECIFIED')}` - "
                           f"{', '.join(model['hosts'])}"],
            ["Command", f"`{gen.get('command', 'NOT SPECIFIED')}`"],
            ["Generated", model["generated"]],
        ]),
        ("h3", "Summary"),
        ("p", "The analysis reads the target's files and never runs an agent."),
        ("p", "It simulates each modelled host loading its session-start files, then each "
              "operation reading what its routing row names."),
        ("p", "Every count is an offline estimate of tokens, not a tokenizer result."),
        ("h3", "Method"),
        ("list", [
            "**Session start**: each host's documented always-loaded files, `@path` imports up to "
            "four hops, always-on rule bodies, model-decision rule descriptions, and the name and "
            "description of each skill and agent. Ambient rows carry the activation evidence, and "
            "conditional or manual rules carry their full-body cost as deferred tokens.",
            "**Scope boundary**: the trace is project-local - user-global rules and skills, cloud "
            "configuration, and installed plugin payloads outside the target are not priced.",
            "**Operations**: rows of routing tables whose first column names a task, request, "
            "trigger, or operation, each `DOC#<phrase>` placeholder expanded to one operation per "
            "heading, and each skill activation.",
            "**Required reads**: files and sections a row names - links, inline paths, `DOC#Heading` "
            "sections, headings named in the row text, `+name` read bundles, and the Read, Load, or "
            "Follow lines of a skill body. A thin adapter skill is followed to its canonical body.",
            "**Conditional reads**: prose documents the required reads point to, up to the trace "
            "depth. They form an upper bound, not an expected cost.",
            "**Pricing**: about four characters per token for ASCII text and two for other "
            "characters, a section priced by its own heading span, an imported file priced with its "
            "importer.",
            "**Operation cost**: min is session start plus required reads, max adds every "
            "conditional read.",
        ]),
        ("h3", "What was checked"),
        ("list", checked),
        ("h3", "Authoritative sources"),
        ("p", "These vendor and specification pages define the loading rules the simulation "
              "follows."),
        ("table", ["Source", "Used for"],
         [[f"[{name}]({url})", use] for name, url, use in AUTHORITATIVE_SOURCES]),
        ("p", "The character-per-token ratio for non-English text and the 5,000 and 20,000-token "
              "budgets are this tool's heuristics, not vendor rules."),
    ]


CONSTRAINTS = [
    ["Claude Code imports", "`@path` up to 4 hops, loaded with the importer", "Claude Code memory docs"],
    ["Claude Code AGENTS.md", "read only without a CLAUDE.md, or via `@AGENTS.md`", "Claude Code memory docs"],
    ["CLAUDE.md size", "under 200 lines", "Claude Code memory docs"],
    ["Codex AGENTS.md", "one file per directory, 32 KiB combined", "Codex AGENTS.md docs"],
    ["Skill metadata", "~100 tokens per skill, preloaded", "agentskills.io"],
    ["SKILL.md body", "under 500 lines and 5,000 tokens", "agentskills.io"],
]


def median(values: list[int]) -> int:
    if not values:
        return 0
    ordered = sorted(values)
    return ordered[len(ordered) // 2]


# -- renderers --------------------------------------------------------------------------------

def md_cell(text: str) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ").replace("\u2026", "...")


def render_md(model: dict, secs: list[dict]) -> str:
    """Plain-text-readable Markdown: purpose first, one sentence per paragraph, aligned tables, no H4."""
    secs = sorted(secs, key=lambda x: x["num"])
    out = [f"# Agent Intake Report - {model.get('title', model['target'])}", "",
           "> **Purpose:** What a coding agent loads from this target before a request, which "
           "operations its instructions offer, and what each operation's read path costs.", ""]
    out += md_table(["Field", "Value"], [
        ["Target", f"`{model['target']}`"], ["Generated", model["generated"]],
        ["Hosts", ", ".join(model["hosts"])]])
    out += [""]
    out += md_table(["#", "Section", "Description"],
                    [[str(x["num"]), f"[{x['title']}](#{x['num']}-{slug(x['title'])})", x["desc"]]
                     for x in secs])
    for x in secs:
        out += ["", f"## {x['num']}. {x['title']}", ""]
        for block in x["blocks"]:
            out += md_block(block) + [""]
    text = "\n".join(line.rstrip() for line in out).replace("\u2026", "...")
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.rstrip() + "\n"


def md_table(header: list[str], rows: list[list[str]]) -> list[str]:
    """A table aligned by source width, the layout scripts/format-table.py produces."""
    cells = [[md_cell(c) for c in header]] + [[md_cell(c) for c in row] for row in rows]
    widths = [max(len(r[i]) if i < len(r) else 0 for r in cells) for i in range(len(header))]
    widths = [max(w, 1) for w in widths]
    line = lambda r: "| " + " | ".join((r[i] if i < len(r) else "").ljust(widths[i])
                                       for i in range(len(header))) + " |"
    return [line(cells[0]), "|" + "|".join("-" * (w + 2) for w in widths) + "|"] + \
        [line(r) for r in cells[1:]]


def sentences(text: str) -> list[str]:
    """Split prose into one sentence per paragraph, leaving code spans intact."""
    parts = re.split(r"(?<=[.!?])\s+(?=[A-Z`*\[])", text.strip())
    return [p.replace("; ", ", ") for p in parts if p]


def slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def md_block(block) -> list[str]:
    kind = block[0]
    if kind == "p":
        return [line for sent in sentences(block[1]) for line in (sent, "")][:-1]
    if kind == "callout":
        return [line for sent in sentences(block[1]) for line in (f"> {sent}", ">")][:-1]
    if kind == "h3":
        return [f"### {block[1]}"]
    if kind == "list":
        return [f"- {item.replace('; ', ', ')}" for item in block[1]]
    if kind == "table":
        return md_table(block[1], block[2])
    if kind == "mermaid":
        caption = block[2][0].upper() + block[2][1:]
        return [f"Figure: {caption}.", "", "```mermaid", *diagram_mermaid(block[1]), "```"]
    if kind == "note":
        sents = sentences(block[1])
        sents[0] = "Note: " + sents[0][0].lower() + sents[0][1:]
        return [line for sent in sents for line in (sent, "")][:-1]
    if kind == "kpis":
        return md_table(["Measure", "Value", "Context"],
                        [[t[0], f"**{t[1]}**", t[2]] for t in block[1]])
    if kind == "stack":
        rows, peak, legend = block[1], block[2] or 1, block[3]
        table = []
        for host, parts, total, note in rows:
            values = dict(parts)
            table.append([host] + [f"~{values[n]:,}" if n in values else "-" for n in legend]
                         + [note])
        return md_table(["Host"] + legend + ["Total"], table)
    if kind == "findings":
        return md_table(["Severity", "Finding", "Recommendation", "Saving"],
                        [[f["severity"], f["text"], f.get("advice", ""),
                          f"up to ~{f['saving']:,}" if f.get("saving") else "-"]
                         for f in block[1]])
    if kind == "details":
        out = [f"### {block[1]}", ""]
        for inner in block[2]:
            out += md_block(inner) + [""]
        return out[:-1]
    if kind == "bars":
        peak = max((mx for _, _, mx in block[1]), default=1) or 1
        lines = ["```"]
        for name, mn, mx in block[1]:
            bar = "=" * max(1, round(28 * mn / peak)) + "." * round(28 * (mx - mn) / peak)
            lines.append(f"{name[:34]:<34} {bar} {k(mn)}-{k(mx)}")
        return lines + ["```"]
    return []


def inline_html(text: str) -> str:
    escaped = html.escape(str(text))
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    escaped = re.sub(r"\[([^\]]+)\]\((https?://[^)\s]+)\)", r'<a href="\2">\1</a>', escaped)
    return re.sub(r"\*\*([^*]+)\*\*", r"<strong>\1</strong>", escaped)


def html_block(block) -> str:
    kind = block[0]
    if kind == "p":
        return f"<p>{inline_html(block[1])}</p>"
    if kind == "callout":
        return f'<div class="stmt">{inline_html(block[1])}</div>'
    if kind == "h3":
        return f"<h3>{inline_html(block[1])}</h3>"
    if kind == "list":
        return "<ul>" + "".join(f"<li>{inline_html(i)}</li>" for i in block[1]) + "</ul>"
    if kind == "table":
        head = "".join(f"<th>{inline_html(h)}</th>" for h in block[1])
        body = "".join("<tr>" + "".join(f"<td>{inline_html(c)}</td>" for c in row) + "</tr>"
                       for row in block[2])
        return f'<div class="table-wrap"><table><thead><tr>{head}</tr></thead><tbody>{body}</tbody></table></div>'
    if kind == "mermaid":
        return (f'<figure class="diagram">{diagram_svg(block[1], block[2])}'
                f"<figcaption>{inline_html(block[2])}</figcaption></figure>")
    if kind == "note":
        return f'<p class="note">{inline_html(block[1])}</p>'
    if kind == "kpis":
        tiles = "".join(f'<div class="kpi {tone}"><div class="kpi-label">{html.escape(lbl)}</div>'
                        f'<div class="kpi-value">{html.escape(val)}</div>'
                        f'<div class="kpi-note">{html.escape(note)}</div></div>'
                        for lbl, val, note, tone in block[1])
        return f'<div class="kpis">{tiles}</div>'
    if kind == "stack":
        rows, peak, legend = block[1], block[2] or 1, block[3]
        out = ['<div class="stack">']
        for host, parts, total, note in rows:
            segs = "".join(f'<span class="seg seg-{legend.index(n)}" style="width:{100 * v / peak:.2f}%" '
                           f'title="{html.escape(n)} ~{v:,}"></span>' for n, v in parts if v)
            out.append(f'<div class="stack-row"><span class="stack-label">{html.escape(host)}</span>'
                       f'<span class="stack-track">{segs}</span>'
                       f'<span class="stack-value">{html.escape(note)}</span></div>')
        out.append('<div class="legend">' + "".join(
            f'<span><i class="seg seg-{i}"></i>{html.escape(n)}</span>' for i, n in enumerate(legend))
            + "</div></div>")
        return "".join(out)
    if kind == "findings":
        items = []
        for f in block[1]:
            saving = (f'<span class="saving">saves up to ~{f["saving"]:,} per run</span>'
                      if f.get("saving") else "")
            items.append(f'<li class="finding sev-{f["severity"]}"><span class="badge">'
                         f'{SEVERITY_ICON.get(f["severity"], "")} {f["severity"]}</span>'
                         f'<div><div class="finding-text">{inline_html(f["text"])}</div>'
                         f'<div class="finding-advice">{inline_html(f.get("advice", ""))} {saving}'
                         f'</div></div></li>')
        return '<ul class="findings">' + "".join(items) + "</ul>"
    if kind == "details":
        inner = "".join(html_block(b) for b in block[2])
        fold = "" if block[3] else " data-fold"
        return (f'<details open{fold}><summary>{inline_html(block[1])}</summary>'
                f'<div class="details-body">{inner}</div></details>')
    if kind == "bars":
        peak = max((mx for _, _, mx in block[1]), default=1) or 1
        rows = []
        for name, mn, mx in block[1]:
            rows.append(f'<div class="bar-row"><span class="bar-label">{html.escape(name)}</span>'
                        f'<span class="bar-track"><span class="bar-min" style="width:{100 * mn / peak:.1f}%"></span>'
                        f'<span class="bar-max" style="width:{100 * (mx - mn) / peak:.1f}%"></span></span>'
                        f'<span class="bar-value">{k(mn)}-{k(mx)}</span></div>')
        return '<div class="bars">' + "".join(rows) + "</div>"
    return ""


def render_html(model: dict, secs: list[dict], template: Path, style: str = "arc42") -> str:
    groups = [("Requirements and quality", [1, 2, 10, 11]),
              ("Structures and paths", [3, 5, 6, 7]),
              ("Concepts and decisions", [4, 8, 9, 12, 13])]
    if style != "arc42":
        groups = [("Report", [s["num"] for s in secs])]
    by_num = {s["num"]: s for s in secs}
    toc = []
    for title, nums in groups:
        links = "".join(f'<a href="#{by_num[n]["id"]}"><span class="num">{n}</span><span>'
                        f'{html.escape(by_num[n]["title"])}<span class="desc">'
                        f'{html.escape(by_num[n]["desc"])}</span></span></a>' for n in nums)
        toc.append(f'<div class="toc-group"><div class="toc-group-label">{title}</div>{links}</div>')
    body = []
    for s in secs:
        inner = "".join(html_block(b) for b in s["blocks"])
        body.append(f'<section id="{s["id"]}"><h2><span class="sec-num">{s["num"]}</span>'
                    f'{html.escape(s["title"])}</h2>{inner}</section>')
    meta = "".join(f"<tr><td>{html.escape(a)}</td><td>{inline_html(b)}</td></tr>" for a, b in [
        ("Target", f"`{model['target']}`"), ("Generated", model["generated"]),
        ("Hosts", ", ".join(model["hosts"])), ("Estimator", model["estimator"])])
    values = {
        "report-title": html.escape(f"Agent Intake Report - {model.get('title', model['target'])}"),
        "report-target": html.escape(model.get("title", model["target"])),
        "report-generated": html.escape(model["generated"]),
        "report-meta": meta, "report-toc": "".join(toc), "report-body": "".join(body),
    }
    text = template.read_text(encoding="utf-8")
    return re.sub(r"\{\{\s*([a-z-]+)\s*\}\}", lambda m: values.get(m.group(1), m.group(0)), text)


def render_text(model: dict, top: int) -> str:
    out = [f"intake target={model['target']} projects={len(model['projects'])} "
           f"hosts={','.join(model['hosts'])}"]
    for p in model["projects"]:
        ambient = " ".join(f"{h}~{t}" for h, t in p["ambient_tokens"].items())
        out.append(f"project={p['name']} ambient[{ambient}] operations={len(p['operations'])} "
                   f"docs={p['markdown_files']} findings={len(p['findings'])}")
        for op in sorted(p["operations"], key=lambda o: -o["max_tokens"])[:top]:
            out.append(f"  op min~{op['min_tokens']:>6} max~{op['max_tokens']:>6} "
                       f"reads={len(op['path']['required'])} {op['name']}")
        for f in p["findings"]:
            out.append(f"  {f['severity'].upper():<6} {f['kind']}: {f['text']}")
    return "\n".join(out) + "\n"


HOST_SCOPES = {"all": list(HOSTS), "minimal": ["claude", "codex"]}
AGENT_MARKERS = [("CLAUDECODE", "claude", "Claude Code"), ("CLAUDE_CODE_", "claude", "Claude Code"),
                 ("CODEX_", "codex", "Codex"), ("CURSOR_TRACE_ID", "cursor", "Cursor"),
                 ("GEMINI_CLI", "gemini", "Gemini CLI")]


def public_args(argv: list[str]) -> str:
    """The command line without paths - `--out` and absolute paths stay private."""
    out, skip = [], False
    for arg in argv:
        if skip:
            skip = False
            continue
        if arg in ("--out", "--template"):
            skip = True
            continue
        if re.match(r"^([A-Za-z]:[\/]|/)", arg):
            continue
        out.append(arg if " " not in arg else f'"{arg}"')
    return " ".join(out)


def skill_version() -> str:
    match = re.search(r'version:\s*"([^"]+)"',
                      (SKILL_ROOT / "SKILL.md").read_text(encoding="utf-8", errors="replace"))
    return match.group(1) if match else "NOT SPECIFIED"


def detect_agent() -> tuple[str, str] | None:
    """Host key and product name from environment markers, or None."""
    import os
    if os.environ.get("AI_AGENT", "").startswith("devin_"):
        return "devin", "Devin"
    for marker, host, product in AGENT_MARKERS:
        if any(name == marker or (marker.endswith("_") and name.startswith(marker))
               for name in os.environ):
            return host, product
    return None


def resolve_hosts(raw: str) -> list[str]:
    """`all`, `minimal` (Claude Code and Codex), `self` (the running agent), or a list."""
    if raw in HOST_SCOPES:
        return HOST_SCOPES[raw]
    if raw == "self":
        found = detect_agent()
        return [found[0]] if found else []
    return [h.strip() for h in raw.split(",") if h.strip()]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("target")
    parser.add_argument("--host", default="self",
                        help="self (the running agent, default), minimal (claude,codex), all, "
                             "or a comma list of: " + ", ".join(HOSTS))
    parser.add_argument("--agent", help="agent product that generated the report")
    parser.add_argument("--model", help="model that generated the report")
    parser.add_argument("--format", choices=["text", "json", "md", "html"], default="text")
    parser.add_argument("--out", help="write the report to this file instead of stdout")
    parser.add_argument("--depth", type=int, default=2,
                        help="read-path depth: 1 required only, 2 adds conditional reads")
    parser.add_argument("--top", type=int, default=8, help="operations drawn as path diagrams")
    parser.add_argument("--style", choices=sorted(TEMPLATES), default="intake",
                        help="report layout: intake (dashboard, default) or arc42 (12 sections)")
    parser.add_argument("--template", help="HTML template overriding the style's default")
    parser.add_argument("--window", type=int, default=200000,
                        help="context window size the shares assume (default 200000)")
    parser.add_argument("--title", help="project name shown in the report title")
    parser.add_argument("--target-name", help="logical target name used across the model and report")
    parser.add_argument("--draw", default="",
                        help="also draw operation kinds: routing includes skill-route rows; "
                             "expanded, activation, skill-route draw exact kinds (comma list)")
    args = parser.parse_args()

    target = Path(args.target).resolve()
    if not target.is_dir():
        print(f"FAIL target is not a directory: {args.target}", file=sys.stderr)
        return 2
    hosts = resolve_hosts(args.host)
    if not hosts:
        parser.error("--host self could not detect the running agent - name the host instead")
    unknown = [h for h in hosts if h not in HOSTS]
    if unknown:
        parser.error(f"unknown host(s): {', '.join(unknown)}")
    model = analyze(target, hosts, max(1, args.depth))
    model["window"] = args.window
    detected = detect_agent()
    model["generator"] = {
        "agent": args.agent or (detected[1] if detected else "NOT SPECIFIED"),
        "model": args.model or "NOT SPECIFIED",
        "tool": f"forge-skill {skill_version()} scripts/trace-intake.py",
        "command": "trace-intake.py <target> " + public_args(sys.argv[2:]),
        "host_scope": args.host,
    }
    if args.target_name:
        model["target"] = args.target_name
        if len(model["projects"]) == 1:
            model["projects"][0]["name"] = args.target_name
    if args.title:
        model["title"] = args.title
    if not model["projects"]:
        print("FAIL no instruction surface found (AGENTS.md, CLAUDE.md, SKILL.md, ...)",
              file=sys.stderr)
        return 2
    if args.format == "json":
        text = json.dumps(model, indent=2, default=lambda o: getattr(o, "key", str(o)))
    elif args.format == "text":
        text = render_text(model, args.top)
    else:
        draw = {d.strip() for d in args.draw.split(",") if d.strip()}
        secs = build_intake(model, args.top, draw, args.window) if args.style == "intake" \
            else build_sections(model, args.top, draw)
        template = Path(args.template) if args.template else TEMPLATES[args.style]
        text = render_md(model, secs) if args.format == "md" else \
            render_html(model, secs, template, args.style)
    if args.out:
        Path(args.out).write_text(text, encoding="utf-8")
        print(f"wrote {args.out} ({len(text.encode('utf-8')):,} bytes)")
    else:
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stdout.write(text)
    return 0


if __name__ == "__main__":
    sys.exit(main())
