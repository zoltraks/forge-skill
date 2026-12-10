#!/usr/bin/env python3
"""Check relative Markdown links, anchors, and referenced skill files.

The checker combines strict root-navigation checks with conservative scanning
of rule documents. Fenced code blocks are opaque, Markdown anchors are checked
against GitHub-style heading slugs, root directories are discovered from the
target tree, and member policy can refine the scan through
``scripts/tooling.json``::

    {
      "version": 1,
      "check_references": {
        "known_dirs": ["types", "process"],
        "excluded_dirs": ["docs", "templates"],
        "example_dirs": ["docs", "work"],
        "root_files": ["SKILL.md", "README.md"],
        "strict_unknown": false,
        "deliverable_paths": ["docs/GUIDELINES.md"]
      }
    }

Bare filenames are checked only when they name a conventional root file or use
a repository-tool/document prefix; otherwise they are usually examples of a
target project's files. Slash paths under a discovered or configured root are
verified. With ``strict_unknown`` a missing path in any other first-level
namespace reports UNKNOWN_FILE instead of being treated as an example.

Usage: python3 scripts/check-references.py [skill-directory]
Exit statuses: 0 = references resolve, 1 = findings or usage error.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlsplit

FENCE = re.compile(r"^\s*(`{3,}|~{3,})")
MARKDOWN_LINK = re.compile(r"!?\[[^\]]*\]\(([^)]+)\)")
BACKTICK_SLASH_PATH = re.compile(r"`((?:\.{1,2}/)?[A-Za-z0-9_.-]+(?:/[A-Za-z0-9_.-]+)+)`")
BACKTICK_FILENAME = re.compile(
    r"`([A-Za-z0-9_-]+\.(?:md|py|json|txt|tsv|ya?ml|html|css|js|svg|png|jpe?g|ico|gif))`"
)
PATH_SUFFIX = re.compile(r"\.(?:md|py|json|txt|tsv|ya?ml|html|css|js|svg|png|jpe?g|ico|gif)$", re.I)

BASE_SKIPPED = {"work", ".git", "node_modules", "__pycache__"}
DEFAULT_REPO_PREFIXES = (
    "check-", "format-", "validate-", "align-", "census-", "detect-",
    "diff-", "normalize-", "reflow-", "renumber-", "split-", "wrap-",
)
DEFAULT_ROOT_DOCS = {
    "SKILL.md", "README.md", "AGENTS.md", "CHANGELOG.md", "LICENSE.md",
    "MAINTENANCE.md", "STYLE.md", "VERSIONING.md", "SECURITY.md",
    "CONTRIBUTING.md", "COPYRIGHTS.md", "evals.json",
}


def load_config(root: Path) -> dict:
    path = root / "scripts" / "tooling.json"
    if not path.is_file():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    config = data.get("check_references", {}) if isinstance(data, dict) else {}
    return config if isinstance(config, dict) else {}


def strings(config: dict, key: str, default):
    value = config.get(key, default)
    if not isinstance(value, list):
        return list(default)
    return [item for item in value if isinstance(item, str) and item]


def markdown_files(root: Path, excluded: set[str]):
    skipped = BASE_SKIPPED | excluded
    for base, directories, names in os.walk(root):
        directories[:] = sorted(name for name in directories if name not in skipped)
        for name in names:
            if name.lower().endswith(".md"):
                yield Path(base) / name


def heading_slugs(text: str) -> set[str]:
    seen = {}
    slugs = set()
    for heading in re.findall(r"^#{1,6}\s+(.+?)\s*$", text, re.M):
        base = re.sub(r"\s+", "-", re.sub(r"[^\w\s-]", "", heading.lower()).strip())
        index = seen.get(base, 0)
        seen[base] = index + 1
        slugs.add(base if index == 0 else f"{base}-{index}")
    return slugs


def outside_fences(text: str) -> str:
    kept = []
    fence = None
    for line in text.splitlines():
        marker = FENCE.match(line)
        if marker:
            token = marker.group(1)
            if fence is None:
                fence = (token[0], len(token))
            elif token[0] == fence[0] and len(token) >= fence[1]:
                fence = None
            continue
        if fence is None:
            kept.append(line)
    return "\n".join(kept)


def targets_from_text(text: str):
    content = outside_fences(text)
    # Inline-code examples are patterns, not navigable links. Slash-shaped
    # backtick terms are still harvested separately below.
    link_content = re.sub(r"(?<!`)`[^`\n]+`(?!`)", "", content)
    for match in MARKDOWN_LINK.finditer(link_content):
        target = match.group(1).strip().split()[0].strip("<>")
        yield target, "link"
    for match in BACKTICK_SLASH_PATH.finditer(content):
        yield match.group(1), "slash"
    for match in BACKTICK_FILENAME.finditer(content):
        yield match.group(1), "file"


def check_target(source: Path, root: Path, raw_target: str, kind: str, text: str,
                 profile: dict, errors: list[str], checked: set) -> None:
    target = unquote(raw_target)
    if kind == "link" and target.startswith("#"):
        fragment = unquote(target[1:])
        if fragment and fragment not in heading_slugs(text):
            errors.append(f"{source.relative_to(root).as_posix()}: missing anchor {raw_target}")
        return
    if target.startswith(("http://", "https://", "mailto:", "tel:", "data:", "<")):
        return
    split = urlsplit(target)
    path_text = unquote(split.path)
    fragment = unquote(split.fragment)
    if not path_text or not PATH_SUFFIX.search(path_text):
        return
    if path_text.removeprefix("./") in set(profile["deliverable_paths"]):
        return

    root_dirs = profile["root_dirs"]
    known_dirs = set(profile["known_dirs"]) | root_dirs
    example_dirs = set(profile["example_dirs"])
    strict_unknown = bool(profile.get("strict_unknown"))

    if kind == "link" and "/" not in path_text:
        candidates = [source.parent / path_text, root / path_text]
        destination = next((item.resolve() for item in candidates if item.is_file()), None)
        if destination is None:
            errors.append(f"{source.relative_to(root).as_posix()}: missing {raw_target}")
            return
    elif kind == "file":
        candidates = [source.parent / path_text, root / path_text]
        destination = next((item.resolve() for item in candidates if item.is_file()), None)
        if destination is None:
            name = Path(path_text).name
            if name in profile["root_doc_names"] or name.startswith(tuple(profile["repo_prefixes"])):
                errors.append(f"{source.relative_to(root).as_posix()}: missing {raw_target}")
            return
    else:
        normalized = path_text.removeprefix("./")
        first = normalized.split("/", 1)[0]
        explicit = path_text.startswith(("./", "../"))
        if not explicit and first in example_dirs:
            return
        if not explicit and first not in known_dirs:
            if strict_unknown and "/" in normalized:
                errors.append(f"{source.relative_to(root).as_posix()}: UNKNOWN_FILE: {raw_target}")
            return
        base = source.parent if explicit else root
        destination = (base / path_text).resolve()
        try:
            destination.relative_to(root)
        except ValueError:
            errors.append(f"{source.relative_to(root).as_posix()}: escapes skill root {raw_target}")
            return

    key = (source, destination, fragment)
    if key in checked:
        return
    checked.add(key)
    if not destination.is_file() and not destination.is_dir():
        normalized = path_text.removeprefix("./")
        first = normalized.split("/", 1)[0]
        if kind != "file" and first in profile["known_dirs"] and first not in profile["root_dirs"]:
            errors.append(f"{source.relative_to(root).as_posix()}: UNKNOWN_FILE: {raw_target}")
        else:
            errors.append(f"{source.relative_to(root).as_posix()}: missing {raw_target}")
        return
    if fragment and destination.is_file() and destination.suffix.lower() == ".md":
        slugs = heading_slugs(destination.read_text(encoding="utf-8", errors="replace"))
        if fragment not in slugs:
            errors.append(
                f"{source.relative_to(root).as_posix()}: missing anchor #{fragment} in {raw_target}"
            )


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Check relative links and referenced skill resources.")
    parser.add_argument("path", nargs="?", default=".", help="skill directory")
    args = parser.parse_args(argv)
    root = Path(args.path).resolve()
    if not root.is_dir():
        print(f"FAIL path does not exist: {root}")
        return 1

    config = load_config(root)
    root_files = strings(config, "root_files", ["SKILL.md", "README.md"])
    excluded = set(strings(config, "excluded_dirs", ["templates"]))
    profile = {
        "known_dirs": strings(config, "known_dirs", [
            "assessment", "assets", "conventions", "design", "evals", "examples",
            "languages", "process", "references", "scripts", "synthesis",
            "templates", "translations", "types",
        ]),
        "example_dirs": strings(config, "example_dirs", ["docs", "work"]),
        "deliverable_paths": strings(config, "deliverable_paths", []),
        "root_doc_names": set(strings(config, "root_doc_names", sorted(DEFAULT_ROOT_DOCS))),
        "repo_prefixes": strings(config, "repo_prefixes", list(DEFAULT_REPO_PREFIXES)),
        "strict_unknown": config.get("strict_unknown", False),
        "root_dirs": {path.name for path in root.iterdir() if path.is_dir() and path.name not in BASE_SKIPPED},
    }

    errors: list[str] = []
    checked: set = set()
    excluded_paths = strings(config, "excluded_paths", [])
    scan_changelog = bool(config.get("scan_changelog"))
    for source in markdown_files(root, excluded):
        if source.name == "CHANGELOG.md" and not scan_changelog:
            continue
        relative = source.relative_to(root).as_posix()
        if any(relative == item or relative.startswith(item.rstrip("/") + "/") for item in excluded_paths):
            continue
        text = source.read_text(encoding="utf-8", errors="replace")
        strict_root_file = relative in root_files
        for raw_target, kind in targets_from_text(text):
            if kind == "file" and not strict_root_file:
                # Bare filenames inside rule documents are examples or local
                # sibling mentions; only root navigation files are strict.
                continue
            check_target(source, root, raw_target, kind, text, profile, errors, checked)

    if errors:
        print(f"Reference check failed with {len(errors)} broken path(s):")
        for error in errors[:100]:
            print(f"- {error}")
        if len(errors) > 100:
            print(f"- ... omitted {len(errors) - 100} finding(s)")
        return 1
    print(f"PASS internal Markdown/file references resolved ({len(checked)} checked)")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
