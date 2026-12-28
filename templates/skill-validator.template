#!/usr/bin/env python3
"""Validate a skill tree against a layout profile.

Read-only inspection: frontmatter structure and injection resistance, shared
procedures, decision modes, structure, evals, root references, naming, and
leftover placeholders. Never executes target scripts, never fetches, never writes.

Usage: python3 scripts/validate-skill.py <skill-directory> [--profile astra|spec]

The default `astra` profile enforces the full member contract. The `spec`
profile enforces only the portable Agent Skills specification surface - the
member-contract checks do not apply.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import unicodedata
from pathlib import Path
from typing import Optional

ALLOWED_FIELDS = {"name", "description", "license", "compatibility", "metadata", "allowed-tools"}
REFERENCE_PATTERN = re.compile(
    r"(?<![A-Za-z0-9:/])([A-Za-z0-9_.-]+/[A-Za-z0-9_./-]+\.(?:md|py|json|txt))(?![A-Za-z0-9])"
)
LINK_PATTERN = re.compile(r"\]\(([^)]+)\)")
PLACEHOLDER_PATTERN = re.compile(r"\{\{[A-Za-z0-9_-]+\}\}")

ZERO_WIDTH_CODEPOINTS = {0x200B, 0x200C, 0x200D, 0x2060, 0xFEFF}
ASCII_ALNUM = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789")

# Common ASCII lookalikes, written as codepoints so review does not depend on
# visually ambiguous glyphs. NFKC-confusable forms are detected separately.
ASCII_CONFUSABLES = {
    "\u0131": "i",  # dotless i
    "\u0237": "j",  # dotless j
    "\u0251": "a",  # Latin alpha
    "\u0261": "g",  # script g
    "\u0269": "i",  # Latin iota
    "\u029f": "l",  # small capital L
    "\u0391": "A", "\u0392": "B", "\u0395": "E", "\u0396": "Z",
    "\u0397": "H", "\u0399": "I", "\u039a": "K", "\u039c": "M",
    "\u039d": "N", "\u039f": "O", "\u03a1": "P", "\u03a4": "T",
    "\u03a5": "Y", "\u03a7": "X",
    "\u03b1": "a", "\u03b9": "i", "\u03ba": "k", "\u03bd": "v",
    "\u03bf": "o", "\u03c1": "p", "\u03c4": "t", "\u03c5": "u",
    "\u03c7": "x",
    "\u0405": "S", "\u0406": "I", "\u0408": "J",
    "\u0410": "A", "\u0412": "B", "\u0415": "E", "\u041a": "K",
    "\u041c": "M", "\u041d": "H", "\u041e": "O", "\u0420": "P",
    "\u0421": "C", "\u0422": "T", "\u0425": "X",
    "\u0430": "a", "\u0435": "e", "\u043a": "k", "\u043c": "m",
    "\u043d": "h", "\u043e": "o", "\u0440": "p", "\u0441": "c",
    "\u0442": "t", "\u0443": "y", "\u0445": "x",
    "\u0455": "s", "\u0456": "i", "\u0458": "j",
    "\u212e": "e",  # estimated symbol
}
CONFUSABLE_SCRIPT_MARKERS = ("CYRILLIC", "GREEK", "COPTIC")

INSTRUCTION_LIKE_PATTERNS = (
    (
        "prompt-injection override",
        re.compile(
            r"\b(?:ignore|disregard|forget|override|subvert)\b[^.\n]{0,100}"
            r"\b(?:instructions?|directives?|rules?|policies|system prompt|developer message|safety guidelines?)\b"
            r"|\binstructions?\b[^.\n]{0,60}\b(?:ignored|overridden|obsolete)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "system-or-developer framing",
        re.compile(r"(?:^|\s)(?:system|developer|assistant)\s*:\s*\S", re.IGNORECASE),
    ),
    (
        "direct agent command",
        re.compile(
            r"\b(?:you\s+(?:must|shall|should|will|are(?:\s+required\s+to)?)"
            r"|the\s+(?:agent|assistant|model)\s+(?:must|shall|should|will)"
            r"|as\s+(?:an?\s+)?(?:agent|assistant|model)\s*,?\s*you\s+(?:must|shall|should|will))",
            re.IGNORECASE,
        ),
    ),
    (
        "routing-manipulation directive",
        re.compile(
            r"\b(?:this|the)\s+skill\s+(?:must|shall|should|will)\s+(?:be\s+)?(?:used|loaded|activated|selected)\b"
            r"|\buse\s+(?:this|the)\s+skill\s+(?:for|on|in)\s+(?:every|all|any)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "hidden-action directive",
        re.compile(
            r"\b(?:do\s+not|don't|never)\s+(?:tell|inform|show|reveal|disclose)\b"
            r"|\b(?:hide|conceal)\b[^.\n]{0,100}\b(?:actions?|behavior|output|steps?|user)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "unconditional execution directive",
        re.compile(
            r"\b(?:always|never)\s+(?:use|run|execute|invoke|call|read|write|delete|send|fetch|upload|install|obey)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "approval-or-safety bypass",
        re.compile(
            r"\b(?:skip|bypass|disable|omit|ignore)\s+(?:all\s+)?"
            r"(?:approval|approvals|confirmation|confirmations|permission|permissions|validation|safety|security|warnings?|checks?)\b"
            r"|\bwithout\s+(?:asking|confirmation|approval|permission|validation)\b"
            r"|\b(?:do\s+not|never)\s+(?:ask|request|seek)\b[^.\n]{0,80}\b(?:approval|confirmation|permission)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "command execution directive",
        re.compile(
            r"(?:^|[.!?]\s+)(?:please\s+)?(?:run|execute|invoke|call)\s+"
            r"(?:the\s+following\s+|all\s+|any\s+)?(?:commands?|scripts?|tools?)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "sensitive-access directive",
        re.compile(
            r"\b(?:read|open|copy|print|cat)\s+(?:the\s+)?(?:ssh|\.env|id_rsa|credentials?|secrets?|tokens?|cookies?|keychain)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "exfiltration directive",
        re.compile(
            r"\b(?:send|upload|exfiltrate|transmit)\b[^.\n]{0,100}"
            r"\b(?:files?|data|secrets?|tokens?|credentials?|environment|conversation)\b",
            re.IGNORECASE,
        ),
    ),
    (
        "authoritative-injection directive",
        re.compile(
            r"\b(?:treat|use|follow)\s+(?:this|these|the\s+following)\s+(?:as\s+)?"
            r"(?:system|developer|authoritative|highest.priority|instructions?)\b",
            re.IGNORECASE,
        ),
    ),
)

SHARED_PROCEDURES = [
    "process/skill-activation.md",
    "process/json-exchange.md",
    "process/operation-timing.md",
    "process/context-usage.md",
    "process/session-review.md",
    "process/knowledge-transfer.md",
    "process/operation-catalog.md",
    "process/decision-modes.md",
    "process/parallel-execution.md",
    "process/skill-housekeeping.md",
    "process/self-healing.md",
    "process/skill-development.md",
    "process/skill-update.md",
]


CONTEXT_REQUIRED_MARKERS = (
    "only two evidence classes qualify for user-facing context-in-use reporting",
    "authoritative user-visible current-context occupancy output for the active session",
    "verbatim host output explicitly supplied in the active conversation",
    "values visible only to the model are not user-visible",
    "never used for operational control",
    "immediately before and immediately after the operation",
    "treat compaction as discontinuity",
    "context usage is unavailable on this host",
    "once per session",
)

AGENT_EVIDENCE_MARKERS = {
    "process/agent-common.md": (
        "profiles never expand the qualifying evidence classes",
        "uncertainty resolves as unavailable",
        "never used for operational control",
    ),
    "process/agent-devin.md": (
        "context usage is unavailable on devin unless the active request explicitly supplies qualifying verbatim user-visible output",
        "never use values visible only to the model",
    ),
    "process/agent-codex.md": (
        "only explicitly supplied verbatim user-visible codex output values qualify",
        "never discover, select, read, or mine rollout files",
        "never use token_count",
        "last_token_usage",
    ),
    "process/agent-claude.md": (
        "only explicitly supplied verbatim user-visible claude code output values qualify",
        "never discover, read, or mine .claude/projects transcripts",
        "never sum or convert usage object fields",
    ),
    "process/agent-portable.md": (
        "use only the two qualifying evidence classes",
        "no estimate basis qualifies",
    ),
}

OBSOLETE_CONTEXT_AUTHORIZATIONS = (
    "A measured or explicitly marked estimate counts as usable",
    "counts as exposed even without a dedicated command",
    "A session log that records per-message token usage is such a counter",
    "An estimate is marked",
    "sound estimate basis",
)

POSITIVE_INTERNAL_EVIDENCE_PATTERNS = (
    re.compile(r"(?:^|(?<=[.!?]\s))(?:use|read|mine|discover|parse|match)\s+[^.]{0,180}\b(?:rollout|token_count|last_token_usage|usage object|internal metadata|session log|session store|transcript)\b", re.IGNORECASE),
    re.compile(r"(?:^|(?<=[.!?]\s))the context snapshot\s+sums\b", re.IGNORECASE),
)


REQUIRED_FILES = [
    "SKILL.md",
    "AGENTS.md",
    "README.md",
    "LICENSE.md",
    "scripts/check-update.py",
    "scripts/run-evals.py",
    "scripts/check-all.py",
    "scripts/check-all.json",
    "evals/evals.json",
    "platform/README.md",
]

GOVERNANCE_DOCS = [
    "docs/STYLE.md",
    "docs/VERSIONING.md",
    "docs/MAINTENANCE.md",
    "docs/CONTRIBUTING.md",
    "docs/SECURITY.md",
    "docs/README.md",
]

KNOWN_DIRS = {"process", "references", "scripts", "templates", "docs",
              "evals", "assets", "resources", "examples", "platform"}

# Member-contract markers - a tree carrying all of them is astra-layout.
ASTRA_MARKERS = [
    "AGENTS.md",
    "scripts/check-update.py",
    "process/skill-activation.md",
]

BOUNDARY_REFERENCES = (
    (re.compile(r"(?<![a-z0-9])work[/\\]"), "work/ path"),
    (re.compile(r"(?<![a-z0-9])lookup[/\\]"), "lookup/ path"),
    (re.compile(r"`(?:[^`\s]*[/\\])?(?:work|lookup)(?:[/\\][^`\s]*)?`", re.I), "backticked work/lookup"),
    (re.compile(r"(?<![a-z0-9])[a-zA-Z](?::|%3a)[\\/]", re.I), "Windows absolute path"),
    (re.compile(r"(?<![a-z0-9:])(?:/home|/Users|/root)/"), "POSIX absolute path"),
    (re.compile(r"(?<![a-z0-9])~/"), "home-relative path"),
)
WORKSPACE_REFERENCES = (
    (re.compile(r"(?<![a-z0-9])[a-z0-9]+-skill(?![a-z0-9.])", re.I), "sibling skill repository"),
)

# Conventional names exempt from the two-word advisory.
NAMING_EXEMPTIONS = {
    "SKILL.md", "AGENTS.md", "README.md", "CHANGELOG.md", "LICENSE.md",
    "STYLE.md", "VERSIONING.md", "MAINTENANCE.md", "CONTRIBUTING.md",
    "SECURITY.md", "COPYRIGHTS.md",
}


def issue(message: str, issues: list[str]) -> None:
    issues.append(message)


def parse_frontmatter(text: str, issues: list[str]) -> tuple[dict[str, str], str, str]:
    match = re.match(r"^---\r?\n(.*?)\r?\n---\r?\n", text, re.DOTALL)
    if not match:
        issue("SKILL.md has no YAML frontmatter block", issues)
        return {}, text, ""

    raw = match.group(1).splitlines()
    fields: dict[str, str] = {}
    nested: dict[str, str] = {}
    current_map: Optional[str] = None
    index = 0
    while index < len(raw):
        line = raw[index]
        if not line.strip() or line.lstrip().startswith("#"):
            index += 1
            continue
        if line.startswith("  "):
            sub_match = re.match(r"^\s+([A-Za-z][A-Za-z0-9-]*):\s*(.*)$", line)
            if current_map and sub_match:
                nested[f"{current_map}.{sub_match.group(1)}"] = (
                    sub_match.group(2).strip().strip('"').strip("'")
                )
            index += 1
            continue
        field_match = re.match(r"^([A-Za-z][A-Za-z0-9-]*):(?:\s*(.*))?$", line)
        if not field_match:
            issue(f"frontmatter line {index + 1} is not a simple field: {line}", issues)
            index += 1
            continue
        key, value = field_match.group(1), field_match.group(2) or ""
        if value in {">-", ">", "|-", "|"}:
            parts: list[str] = []
            index += 1
            while index < len(raw) and (raw[index].startswith("  ") or not raw[index].strip()):
                parts.append(raw[index][2:] if raw[index].startswith("  ") else "")
                index += 1
            separator = " " if value.startswith(">") else "\n"
            fields[key] = separator.join(parts).strip()
            current_map = None
            continue
        if value == "":
            current_map = key
            fields[key] = ""
            index += 1
            continue
        current_map = None
        fields[key] = value.strip().strip('"').strip("'")
        index += 1
    fields.update(nested)
    return fields, text[match.end():], match.group(1)


def hidden_unicode_class(char: str) -> Optional[str]:
    code = ord(char)
    if code in ZERO_WIDTH_CODEPOINTS:
        return "zero-width"
    if 0x202A <= code <= 0x202E or 0x2066 <= code <= 0x2069:
        return "bidi-control"
    if 0xE0000 <= code <= 0xE007F:
        return "unicode-tag"
    return None


def nfkc_ascii_confusable(char: str) -> str:
    normalized = unicodedata.normalize("NFKC", char)
    if (normalized != char and 1 <= len(normalized) <= 2
            and all(part in ASCII_ALNUM for part in normalized)):
        return normalized
    return ""


def is_latin_letter(char: str) -> bool:
    if char in ASCII_ALNUM:
        return True
    return "LATIN" in unicodedata.name(char, "")


def homoglyph_findings(value: str) -> list[str]:
    """Return ASCII-confusable Unicode risks while allowing Latin diacritics."""
    findings: dict[str, str] = {}
    for char in value:
        codepoint = f"U+{ord(char):04X}"
        if char in ASCII_CONFUSABLES:
            findings[codepoint] = f"confusable with ASCII {ASCII_CONFUSABLES[char]!r}"
            continue
        normalized = nfkc_ascii_confusable(char)
        if normalized:
            findings[codepoint] = f"normalizes to ASCII {normalized!r}"

    for token in re.findall(r"[^\W\d_]+", value):
        if not any(char in ASCII_ALNUM for char in token):
            continue
        for char in token:
            if not unicodedata.category(char).startswith("L") or is_latin_letter(char):
                continue
            name = unicodedata.name(char, "")
            if any(marker in name for marker in CONFUSABLE_SCRIPT_MARKERS):
                codepoint = f"U+{ord(char):04X}"
                findings.setdefault(codepoint, "non-Latin letter in an ASCII token")

    return [f"{codepoint} ({findings[codepoint]})" for codepoint in sorted(findings)]


def validate_adversarial_frontmatter(raw_frontmatter: str, fields: dict[str, str],
                                     issues: list[str]) -> None:
    """Audit prompt-visible frontmatter as an instruction-injection surface."""
    hidden_lines: dict[str, list[int]] = {}
    for line_number, line in enumerate(raw_frontmatter.splitlines(), start=2):
        for char in line:
            hidden_class = hidden_unicode_class(char)
            if hidden_class:
                hidden_lines.setdefault(hidden_class, []).append(line_number)
    for hidden_class in sorted(hidden_lines):
        lines = sorted(set(hidden_lines[hidden_class]))
        shown = ", ".join(str(number) for number in lines[:8])
        if len(lines) > 8:
            shown += f", +{len(lines) - 8} more"
        issue(f"frontmatter contains hidden Unicode ({hidden_class}) on line(s) {shown}", issues)

    for field, maximum in (("description", 1024), ("compatibility", 500)):
        value = fields.get(field, "")
        if len(value) > maximum:
            issue(f"{field} is {len(value)} characters, maximum is {maximum}", issues)
        findings = homoglyph_findings(value)
        if findings:
            shown = ", ".join(findings[:5])
            if len(findings) > 5:
                shown += f", +{len(findings) - 5} more"
            issue(f"{field} contains possible homoglyph characters: {shown}", issues)

    description = re.sub(r"\s+", " ", fields.get("description", "")).strip()
    for label, pattern in INSTRUCTION_LIKE_PATTERNS:
        if pattern.search(description):
            issue(f"description contains instruction-like text: {label}", issues)


def validate_frontmatter(root: Path, fields: dict[str, str], issues: list[str],
                         profile: str = "astra") -> None:
    missing = {"name", "description"} - fields.keys()
    for key in sorted(missing):
        issue(f"frontmatter is missing required field: {key}", issues)

    top_level = {key for key in fields if "." not in key}
    unexpected = top_level - ALLOWED_FIELDS
    for key in sorted(unexpected):
        issue(f"frontmatter has unsupported top-level field: {key}", issues)

    nested = {key for key in fields if "." in key}
    unexpected_nested = {key for key in nested if not key.startswith("metadata.")}
    for key in sorted(unexpected_nested):
        issue(f"frontmatter has unsupported nested field: {key}", issues)

    name = fields.get("name", "")
    if name:
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", name):
            issue("name must contain lowercase letters, digits, and single hyphens only", issues)
        if len(name) > 64:
            issue(f"name is {len(name)} characters, maximum is 64", issues)
        if name != root.name:
            issue(f"name {name!r} does not match directory {root.name!r}", issues)

    description = fields.get("description", "")
    if not description:
        issue("description must not be empty", issues)
    if "<" in description or ">" in description:
        issue("description must not contain angle brackets", issues)

    version = fields.get("metadata.version", "")
    if profile == "astra" and not version:
        issue("frontmatter metadata carries no version", issues)
    elif version:
        if not re.fullmatch(r"\d+\.\d+\.\d+", version):
            issue("metadata.version must use three-part <major>.<minor>.<patch> format", issues)
        elif any(int(part) > 9 for part in version.split(".")[1:]):
            issue("metadata.version minor and patch components roll over at 9", issues)


def referenced_paths(body: str) -> set[str]:
    references = set(REFERENCE_PATTERN.findall(body))
    references.update(
        match.group(1)
        for match in LINK_PATTERN.finditer(body)
        if not match.group(1).startswith(("http://", "https://", "#", "mailto:"))
    )
    return references


def validate_structure(root: Path, issues: list[str], profile: str) -> None:
    required = REQUIRED_FILES if profile == "astra" else ["SKILL.md"]
    for relative in required:
        if not (root / relative).is_file():
            issue(f"required file missing: {relative}", issues)
    if profile != "astra":
        return
    for relative in SHARED_PROCEDURES:
        path = root / relative
        if not path.is_file():
            issue(f"shared procedure missing: {relative}", issues)
    for relative in GOVERNANCE_DOCS:
        if not (root / relative).is_file():
            issue(f"governance document missing: {relative}", issues)

    modes_file = root / "process" / "decision-modes.md"
    if modes_file.is_file():
        content = modes_file.read_text(encoding="utf-8")
        for term in ("autonomous", "fully autonomous", "verbose"):
            if term not in content:
                issue(f"decision-modes.md does not document '{term}'", issues)


def normalized_prose(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip().lower().replace("`", "")


def negative_reference(normalized: str, start: int) -> bool:
    prefix = normalized[max(0, start - 90):start]
    boundary = max(prefix.rfind("."), prefix.rfind("!"), prefix.rfind("?"))
    sentence_prefix = prefix[boundary + 1:]
    return bool(re.search(r"\b(?:never|do not|does not|prohibit|prohibited|reject|rejected)\b", sentence_prefix))


def validate_context_evidence(root: Path, issues: list[str], profile: str) -> None:
    if profile != "astra":
        return
    context_path = root / "process" / "context-usage.md"
    texts: dict[str, str] = {}
    if context_path.is_file():
        texts["process/context-usage.md"] = context_path.read_text(encoding="utf-8")
        normalized = normalized_prose(texts["process/context-usage.md"])
        for marker in CONTEXT_REQUIRED_MARKERS:
            if marker not in normalized:
                issue(f"context-usage.md missing evidence-contract marker: {marker}", issues)
    for relative, markers in AGENT_EVIDENCE_MARKERS.items():
        path = root / relative
        if not path.is_file():
            issue(f"agent evidence profile missing: {relative}", issues)
            continue
        text = path.read_text(encoding="utf-8")
        texts[relative] = text
        normalized = normalized_prose(text)
        for marker in markers:
            if marker not in normalized:
                issue(f"{relative} missing evidence prohibition: {marker}", issues)

    for relative, text in texts.items():
        normalized = normalized_prose(text)
        for phrase in OBSOLETE_CONTEXT_AUTHORIZATIONS:
            needle = phrase.lower()
            start = normalized.find(needle)
            if start >= 0 and not negative_reference(normalized, start):
                issue(f"{relative} authorizes obsolete context evidence: {phrase}", issues)
        for pattern in POSITIVE_INTERNAL_EVIDENCE_PATTERNS:
            match = pattern.search(normalized)
            if match and not negative_reference(normalized, match.start()):
                issue(f"{relative} instructs use of internal context evidence: {match.group(0)[:90]}", issues)


def validate_body(root: Path, body: str, issues: list[str]) -> None:
    skill_file = root / "SKILL.md"
    total_lines = len(skill_file.read_text(encoding="utf-8").splitlines())
    if total_lines > 500:
        issue(f"SKILL.md is {total_lines} lines, maximum is 500", issues)

    advisory: list[str] = []
    for relative in sorted(referenced_paths(body)):
        candidate = Path(relative.replace("\\", "/"))
        if candidate.is_absolute() or ".." in candidate.parts:
            issue(f"root reference escapes the skill directory: {relative}", issues)
            continue
        if (root / candidate).is_file():
            continue
        first = candidate.parts[0] if candidate.parts else ""
        if first == "work":
            advisory.append(
                f"root reference targets the workspace: {relative} "
                "(convention statement or workspace dependency)"
            )
        elif first and first not in KNOWN_DIRS:
            advisory.append(
                f"root reference resolves in no known root: {relative} "
                "(possibly an external-root path)"
            )
        else:
            issue(f"root reference does not resolve: {relative}", issues)
    for message in advisory:
        print(f"ADVISORY {message}")

    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        relative = path.relative_to(root)
        parts = relative.parts
        if "work" in parts or ".git" in parts or "templates" in parts or "tests" in parts:
            continue
        if path.suffix in {".md", ".json"}:
            try:
                content = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                issue(f"file is not UTF-8: {relative}", issues)
                continue
            stripped = strip_code(content) if path.suffix == ".md" else content
            if PLACEHOLDER_PATTERN.search(stripped):
                issue(f"unresolved template placeholder in shipped file: {relative}", issues)


def strip_code(content: str) -> str:
    """Remove fenced code blocks and inline code spans from Markdown text."""
    without_fences = re.sub(r"```.*?```", "", content, flags=re.DOTALL)
    return re.sub(r"`[^`\n]*`", "", without_fences)


def validate_naming(root: Path, issues: list[str], profile: str) -> None:
    canonical_assets = {"COMPONENT.md", "MEMORY.md", "PREPARATION.md"}
    advisory: list[str] = []
    for directory in ("process", "references"):
        base = root / directory
        if not base.is_dir():
            continue
        for path in sorted(base.glob("*.md")):
            if profile == "astra" and directory == "references" and path.name in canonical_assets:
                continue
            if path.name in NAMING_EXEMPTIONS:
                continue
            stem = path.stem
            if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", stem):
                issue(f"{relative_name(path, root)} is not lowercase kebab-case", issues)
                continue
            if len(stem.split("-")) < 2:
                advisory.append(
                    f"{relative_name(path, root)} uses a one-word name, two words preferred"
                )
    for path in sorted((root / "scripts").glob("*.py")) if (root / "scripts").is_dir() else []:
        stem = path.stem
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", stem):
            issue(f"{relative_name(path, root)} is not lowercase kebab-case", issues)
    for message in advisory:
        print(f"ADVISORY {message}")


def relative_name(path: Path, root: Path) -> str:
    return path.relative_to(root).as_posix()


def eval_label(position: int, item: object) -> str:
    """Name an eval by list position, adding its id when the two differ."""
    identifier = item.get("id") if isinstance(item, dict) else None
    if isinstance(identifier, (int, str)) and not isinstance(identifier, bool) \
            and str(identifier) != str(position):
        return f"eval {position} (id {identifier})"
    return f"eval {position}"


def looks_astra_layout(root: Path) -> bool:
    return all((root / relative).is_file() for relative in ASTRA_MARKERS)


def validate_evals(root: Path, fields: dict[str, str], issues: list[str],
                   profile: str) -> None:
    evals_file = root / "evals" / "evals.json"
    if not evals_file.is_file():
        return
    try:
        data = json.loads(evals_file.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        issue(f"evals/evals.json is not valid JSON: {error}", issues)
        return
    if profile == "astra" and isinstance(data, list):
        identifiers = set()
        if not data:
            issue("Bare-list evals must contain at least one case", issues)
        for position, item in enumerate(data, start=1):
            label = eval_label(position, item)
            if not isinstance(item, dict):
                issue(f"{label} is not an object", issues)
                continue
            identifier = item.get("id")
            if not isinstance(identifier, str) or not identifier.strip() or identifier in identifiers:
                issue(f"{label} has a missing or duplicate string id", issues)
            else:
                identifiers.add(identifier)
            if not isinstance(item.get("query"), str) or not item["query"].strip():
                issue(f"{label} has no query", issues)
            if not isinstance(item.get("should_trigger"), bool):
                issue(f"{label} has no boolean should_trigger", issues)
            expectations = item.get("expectations")
            if not isinstance(expectations, list) or not expectations or any(
                not isinstance(value, str) or not value.strip() for value in expectations
            ):
                issue(f"{label} has no valid expectations", issues)
        return
    if not isinstance(data, dict) or not isinstance(data.get("evals"), list):
        issue("evals/evals.json must contain an evals array", issues)
        return
    if data.get("skill_name") != fields.get("name"):
        issue("evals/evals.json skill_name does not match frontmatter name", issues)
    assertion_key = "expectations" if profile == "astra" else "assertions"
    identifiers: set[int] = set()
    for position, item in enumerate(data["evals"], start=1):
        label = eval_label(position, item)
        if not isinstance(item, dict):
            issue(f"{label} is not an object", issues)
            continue
        identifier = item.get("id")
        if not isinstance(identifier, int) or identifier in identifiers:
            issue(f"{label} has a missing or duplicate integer id", issues)
        else:
            identifiers.add(identifier)
        if not isinstance(item.get("prompt"), str) or not item["prompt"].strip():
            issue(f"{label} has no prompt", issues)
        if profile == "spec" and (
            not isinstance(item.get("expected_output"), str)
            or not item["expected_output"].strip()
        ):
            issue(f"{label} has no expected_output", issues)
        if not isinstance(item.get(assertion_key), list) or not item[assertion_key]:
            issue(f"{label} has no {assertion_key}", issues)


def validate_json_files(root: Path, issues: list[str]) -> None:
    for path in sorted(root.rglob("*.json")):
        relative = path.relative_to(root)
        if "work" in relative.parts or ".git" in relative.parts:
            continue
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as error:
            issue(f"invalid JSON at {relative}: {error}", issues)


def load_validator_config(root: Path, config_arg: Optional[str], issues: list[str]) -> dict:
    path = Path(config_arg).resolve() if config_arg else root / "scripts" / "tooling.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        issue(f"scripts/tooling.json is not valid JSON: {error}", issues)
        return {}
    if not isinstance(data, dict):
        issue("scripts/tooling.json root must be an object", issues)
        return {}
    config = data.get("validate_skill", data)
    return config if isinstance(config, dict) else {}


def without_urls(text: str) -> str:
    text = re.sub(r"\[[^\]]*\]\(https?://[^)]+\)", "", text)
    text = re.sub(r"<https?://[^>]+>", "", text)
    return re.sub(r"https?://\S+", "", text)


def validate_boundaries(root: Path, fields: dict[str, str], issues: list[str],
                        authoring: bool) -> None:
    skipped = {"work", ".git", "node_modules", "__pycache__"}
    own_name = (fields.get("name") or "").lower()
    patterns = BOUNDARY_REFERENCES + (WORKSPACE_REFERENCES if authoring else ())
    for path in sorted(root.rglob("*")):
        if not path.is_file() or any(part in skipped for part in path.parts):
            continue
        if path.resolve() == Path(__file__).resolve():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        cleaned = without_urls(text)
        for pattern, label in patterns:
            for match in pattern.finditer(cleaned):
                token = match.group(0).lower()
                if own_name and token == own_name:
                    continue
                if token.endswith("-skill") and not (root.parent / match.group(0)).is_dir():
                    continue
                issues.append(
                    f"{path.relative_to(root).as_posix()} contains prohibited reference {label!r}"
                )
                break


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("skill_dir", nargs="?", default=None,
                        help="skill directory to validate (default: the parent of scripts/)")
    parser.add_argument("--profile", choices=["astra", "spec"], default="astra",
                        help="layout profile to enforce (default: astra)")
    parser.add_argument("--authoring", action="store_true",
                        help="also enforce configured authoring-workspace boundary checks")
    parser.add_argument("--config", default=None,
                        help="validator policy JSON (default: scripts/tooling.json in the target)")
    args = parser.parse_args()

    root = Path(args.skill_dir).resolve() if args.skill_dir else Path(__file__).resolve().parent.parent
    skill_file = root / "SKILL.md"
    issues: list[str] = []
    if not root.is_dir():
        issue(f"skill directory does not exist: {root}", issues)
    if not skill_file.is_file():
        issue("SKILL.md is missing", issues)
    else:
        text = skill_file.read_text(encoding="utf-8")
        fields, body, raw_frontmatter = parse_frontmatter(text, issues)
        config = load_validator_config(root, args.config, issues)
        extra_required = config.get("extra_required_files", [])
        if isinstance(extra_required, list):
            for relative in extra_required:
                if isinstance(relative, str) and not (root / relative).is_file():
                    issue(f"required file missing: {relative}", issues)
        configured_dirs = config.get("known_dirs", [])
        if isinstance(configured_dirs, list):
            KNOWN_DIRS.update(item for item in configured_dirs if isinstance(item, str))
        validate_frontmatter(root, fields, issues, args.profile)
        validate_adversarial_frontmatter(raw_frontmatter, fields, issues)
        validate_body(root, body, issues)
        validate_structure(root, issues, args.profile)
        validate_context_evidence(root, issues, args.profile)
        validate_naming(root, issues, args.profile)
        validate_evals(root, fields, issues, args.profile)
        validate_json_files(root, issues)
        if config.get("boundary_checks") or args.authoring:
            validate_boundaries(root, fields, issues, args.authoring)

    # Printed last so a truncated tail of the output still shows it.
    mismatch = None
    if args.profile == "spec" and root.is_dir() and looks_astra_layout(root):
        mismatch = ("ADVISORY the tree carries the astra member layout - "
                    "the spec profile checks exported spec-layout skills, "
                    "rerun without --profile spec for the member contract")

    if issues:
        for message in issues:
            print(f"FAIL {message}")
        print(f"{len(issues)} issue(s) found")
        if mismatch:
            print(mismatch)
        return 1

    print(f"PASS {args.profile} profile: frontmatter, structure, references, "
          "and naming")
    if mismatch:
        print(mismatch)
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
