#!/usr/bin/env python3
"""Compare or synchronize one named shared file across member checkouts.

Given a collection root and a relative path (for example
scripts/validate-document.py or process/session-review.md), the tool reads
the file at that path inside every member under skills/ and reports which
copies are identical, which differ, and which are absent.

The canonical copy is chosen with --canonical <member>; without it the tool
elects the copy that differs from the fewest others, breaking ties
alphabetically. Differences are reported as added/removed line counts
against the canonical copy.

With --sync the canonical bytes are written to every differing or absent
member copy - the only writes this tool performs, and only on that explicit
flag. A missing canonical copy is a hard error, never auto-created.

The tool warns when the canonical content looks member-specific - template
`{{markers}}` or a member name/id token - because verbatim sync would
propagate the wrong name into sibling packages; render such files per
member instead.

Usage:
  python3 scripts/sync-shared.py <collection-root> <relpath> [<relpath> ...]
  python3 scripts/sync-shared.py <collection-root> <relpath> --canonical <member>
  python3 scripts/sync-shared.py <collection-root> <relpath> --canonical <member> --sync

Multiple relpaths run as one batch with the same canonical-selection and sync
options, so a shared file set can be inspected or synchronized in one call.

Exit statuses: 0 = inspected or synced (findings may exist),
1 = nothing inspectable or sync refused, 2 = usage error.
"""

from __future__ import annotations

import argparse
import difflib
import re
import sys
from pathlib import Path


def member_roots(root: Path) -> list[Path]:
    skills_dir = root / "skills"
    if not skills_dir.is_dir():
        return []
    return sorted(
        path for path in skills_dir.iterdir()
        if path.is_dir() and (path / "SKILL.md").exists())


def line_delta(canonical: bytes, other: bytes) -> str:
    canon_lines = canonical.decode("utf-8", errors="replace").splitlines()
    other_lines = other.decode("utf-8", errors="replace").splitlines()
    added = removed = 0
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(
            None, canon_lines, other_lines).get_opcodes():
        if tag in ("replace", "delete"):
            removed += i2 - i1
        if tag in ("replace", "insert"):
            added += j2 - j1
    return f"+{added}/-{removed}"


def elect_canonical(copies: dict[str, bytes]) -> str:
    def distance(name: str) -> tuple[int, str]:
        return (sum(copies[name] != other for key, other in copies.items()
                    if key != name), name)
    return min(copies, key=distance)


def content_warnings(text: str, member_names: list[str]) -> list[str]:
    warnings = []
    if "{{" in text:
        warnings.append("template markers present - render per member instead of syncing verbatim")
    named = [
        name for name in member_names
        if re.search(rf"(?<![\w-]){re.escape(name)}(?![\w-])", text)
    ]
    if named:
        warnings.append(
            "names member(s) " + ", ".join(sorted(named))
            + " - recipients inherit the wrong name; render per member")
    return warnings


def inspect(root: Path, relpath: str, canonical_name: str | None,
            sync: bool) -> int:
    members = member_roots(root)
    if not members:
        print(f"collection={root.name} state=invalid - no members under skills/")
        return 1
    copies: dict[str, bytes] = {}
    for member in members:
        target = member / relpath
        if target.is_file():
            copies[member.name] = target.read_bytes()
    if not copies:
        print(f"file={relpath} state=invalid - no member carries it")
        return 1
    if canonical_name is not None:
        if canonical_name not in copies:
            print(f"canonical={canonical_name} state=invalid - not among carriers "
                  f"({', '.join(sorted(copies))})")
            return 1
        canonical = canonical_name
    else:
        canonical = elect_canonical(copies)
    canon_bytes = copies[canonical]
    print(f"file={relpath} canonical={canonical} members={len(members)} "
          f"carriers={len(copies)}")
    for warning in content_warnings(
            canon_bytes.decode("utf-8", errors="replace"),
            [member.name for member in members]):
        print(f"warning={relpath} {warning}")
    drift = 0
    for member in members:
        name = member.name
        target = member / relpath
        if name not in copies:
            drift += 1
            if sync:
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(canon_bytes)
                print(f"absent={name} synced")
            else:
                print(f"absent={name}")
            continue
        if name == canonical:
            print(f"identical={name} (canonical)")
            continue
        if copies[name] == canon_bytes:
            print(f"identical={name}")
            continue
        drift += 1
        delta = line_delta(canon_bytes, copies[name])
        if sync:
            target.write_bytes(canon_bytes)
            print(f"differs={name} {delta} synced")
        else:
            print(f"differs={name} {delta}")
    action = "synced" if sync else "inspected"
    print(f"STATUS OK drift={drift} {action}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("root", help="collection root containing skills/<member>/")
    parser.add_argument("relpath", nargs="+", help="shared file path relative to each member")
    parser.add_argument("--canonical", metavar="MEMBER",
                        help="member whose copy is the reference")
    parser.add_argument("--sync", action="store_true",
                        help="write the canonical bytes to differing and absent copies")
    args = parser.parse_args()
    root = Path(args.root).resolve()
    if not root.is_dir():
        print(f"collection={args.root} state=invalid - not a directory")
        return 1
    for relpath in args.relpath:
        if Path(relpath).is_absolute() or ".." in Path(relpath).parts:
            print("state=invalid - relpath must stay inside each member")
            return 2
    status = 0
    for relpath in args.relpath:
        if inspect(root, relpath, args.canonical, args.sync) != 0:
            status = 1
    return status


if __name__ == "__main__":
    sys.exit(main())
