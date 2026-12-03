#!/usr/bin/env python3
"""Check whether the skill's own git repository has incoming updates.

Runs against the skill repository itself, never against an edited subject.
Prints one ``STATUS <verdict>`` line plus ``key=value`` detail lines. Every
update-check outcome exits 0 so callers can branch on the verdict rather than
the process status; only argparse usage errors use argparse's own exit status.

Verdicts: NO-REPO, GIT-MISSING, NO-UPSTREAM, FETCH-FAILED, CHECK-FAILED,
UP-TO-DATE, and UPDATE-AVAILABLE. Verdicts after upstream resolution carry
``upstream``, ``tip_sha``, and ``tip_date`` when available. UPDATE-AVAILABLE
also carries ``ahead``, ``behind``, ``dirty``, up to ten ``incoming_<n>``
commit lines, ``incoming_total``, optional ``incoming_truncated``,
``changed_files``, ``changed_scripts``, and ``changed_skill``.

The fetch is the only network operation. It is non-interactive and honors the
repository's ``core.sshCommand`` before falling back to BatchMode SSH.

Usage: python3 scripts/check-update.py [skill-directory]
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
from functools import lru_cache
from pathlib import Path
from typing import Optional

FETCH_TIMEOUT = 20
GIT_TIMEOUT = 15


@lru_cache(maxsize=None)
def ssh_command(root: Path) -> Optional[str]:
    """Resolve the SSH command for fetches without discarding repo policy."""
    if os.environ.get("GIT_SSH"):
        return None
    try:
        cfg = subprocess.run(
            ["git", "-C", str(root), "config", "--get", "core.sshCommand"],
            capture_output=True, encoding="utf-8", errors="replace",
            timeout=GIT_TIMEOUT,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return "ssh -o BatchMode=yes"
    base = cfg.stdout.strip() if cfg.returncode == 0 else ""
    if not base:
        return "ssh -o BatchMode=yes"
    program = Path(base.split()[0].strip('"')).name.lower()
    if program.startswith("ssh"):
        return f"{base} -o BatchMode=yes"
    return base


def git(root: Path, *args: str, timeout: int = GIT_TIMEOUT):
    env = dict(os.environ)
    env.setdefault("GIT_TERMINAL_PROMPT", "0")
    if "GIT_SSH_COMMAND" not in env:
        command = ssh_command(root)
        if command:
            env["GIT_SSH_COMMAND"] = command
    try:
        return subprocess.run(
            ["git", "-C", str(root), *args],
            capture_output=True, encoding="utf-8", errors="replace",
            timeout=timeout, env=env,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return None


def verdict(status: str, **details: str) -> int:
    print(f"STATUS {status}")
    for key, value in details.items():
        print(f"{key}={value}")
    return 0


def tip_details(root: Path) -> dict:
    tip = git(root, "log", "-1", "--format=%H %cs", "@{u}")
    if tip is None or tip.returncode != 0:
        return {}
    parts = tip.stdout.strip().split()
    if len(parts) != 2:
        return {}
    return {"tip_sha": parts[0], "tip_date": parts[1]}


def incoming_details(root: Path, cap: int = 10) -> dict:
    details = {}
    log = git(root, "log", "--format=%h %s", "HEAD..@{u}")
    if log is not None and log.returncode == 0:
        commits = [line.strip() for line in log.stdout.splitlines() if line.strip()]
        details["incoming_total"] = str(len(commits))
        for index, entry in enumerate(commits[:cap], start=1):
            details[f"incoming_{index}"] = entry
        if len(commits) > cap:
            details["incoming_truncated"] = "yes"
    names = git(root, "diff", "--name-only", "HEAD..@{u}")
    if names is not None and names.returncode == 0:
        files = [line.strip() for line in names.stdout.splitlines() if line.strip()]
        details["changed_files"] = str(len(files))
        details["changed_scripts"] = "yes" if any(name.startswith("scripts/") for name in files) else "no"
        details["changed_skill"] = "yes" if "SKILL.md" in files else "no"
    return details


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(
        description="Check the skill repository for incoming upstream updates."
    )
    parser.add_argument(
        "skill_dir", nargs="?", default=None,
        help="skill directory (default: the parent of scripts/)",
    )
    args = parser.parse_args(argv)
    root = Path(args.skill_dir).resolve() if args.skill_dir else Path(__file__).resolve().parent.parent

    inside = git(root, "rev-parse", "--is-inside-work-tree")
    if inside is None:
        missing = git(root, "--version")
        if missing is None:
            return verdict("GIT-MISSING")
        return verdict("NO-REPO")
    if inside.returncode != 0 or inside.stdout.strip() != "true":
        return verdict("NO-REPO")

    upstream = git(root, "rev-parse", "--abbrev-ref", "--symbolic-full-name", "@{u}")
    if upstream is None or upstream.returncode != 0 or not upstream.stdout.strip():
        return verdict("NO-UPSTREAM")
    upstream_ref = upstream.stdout.strip()

    fetch = git(root, "fetch", "--quiet", timeout=FETCH_TIMEOUT)
    if fetch is None or fetch.returncode != 0:
        return verdict("FETCH-FAILED", upstream=upstream_ref)

    tip = tip_details(root)
    counts = git(root, "rev-list", "--left-right", "--count", "HEAD...@{u}")
    if counts is None or counts.returncode != 0:
        return verdict("CHECK-FAILED", upstream=upstream_ref, **tip)
    parts = counts.stdout.split()
    if len(parts) != 2:
        return verdict("CHECK-FAILED", upstream=upstream_ref, **tip)
    ahead, behind = parts
    details = {"upstream": upstream_ref, "ahead": ahead, "behind": behind, **tip}
    if behind == "0":
        return verdict("UP-TO-DATE", **details)

    status = git(root, "status", "--porcelain")
    if status is None or status.returncode != 0:
        return verdict("CHECK-FAILED", **details)
    details["dirty"] = "yes" if status.stdout.strip() else "no"
    details.update(incoming_details(root))
    return verdict("UPDATE-AVAILABLE", **details)


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
