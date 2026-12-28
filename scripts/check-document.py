#!/usr/bin/env python3
"""Run the skill's standard non-mutating document checks in one command.

Executes the skill's mechanical document battery against a single file and
prints a consolidated verdict line per tool, so one invocation replaces a run
of each checker separately:

    detect-encoding.py            report only, never gates
    validate-document.py          gates
    format-table.py --check       gates
    align-comments.py --check     gates
    reflow-prose.py --wrap/--unwrap --check   advisory unless --layout picks a side
    split-sentences.py --check    runs only with --split, in the mode the
                                  document configuration declares through
                                  `sentence_layout` - `paragraphs`/`separated`
                                  selects --paragraphs, `flow`/`flowing`/`packed`
                                  selects --flow, anything else keeps the
                                  sentence-per-line default
    diff-content.py               runs only with --baseline

The optional checks - --polish, --english, --german, --french, --spanish,
--consistency, --type, --parity, and --title-agreement - run the tools this
skill declares under `optional` in
`scripts/document-checks.json`, which also names the per-document
configuration file (`document_config`), the skill-root environment variable
(`root_env`), and the repair tool (`fixer`). A check the skill does not
declare reports SKIP and never gates.

Tools are located next to this script, else under ``--skill-root <dir>``,
the declared ``root_env`` variable, or ``DOCUMENT_CHECKS_ROOT`` - running from
the skill tree needs no flag at all. A missing tool reports SKIP and never
gates.

Usage:
    python check-document.py <file.md|dir> [--width N] [--payload-markdown]

Passing a directory sweeps every ``*.md`` under it recursively - ``.git`` and
workspace trees are skipped - running the same battery per file and closing
with an aggregate verdict. Per-file arguments apply to every file.
        [--layout wrap|unwrap] [--split] [--polish] [--english]
        [--german] [--french] [--spanish] [--consistency] [--type <slug-or-path>]
        [--language <code-or-path>] [--baseline <file>] [--normalize-chars]
        [--parity <source.md>] [--terms <glossary.md> ...]
        [--expect-map <file> ...] [--eol lf|crlf] [--title-agreement]
        [--skill-root <dir>] [--exclude NAME ...] [--gated-only]
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path

CHECKS_FILE = "document-checks.json"
GENERIC_ROOT_ENV = "DOCUMENT_CHECKS_ROOT"


def load_checks(skill_root: Path | None = None) -> dict:
    """Read this skill's scripts/document-checks.json - beside this script
    first, then under the skill root. A missing or invalid file declares
    nothing, so only the core battery runs."""
    probes = [Path(__file__).resolve().parent / CHECKS_FILE]
    if skill_root is not None:
        probes += [skill_root / "scripts" / CHECKS_FILE, skill_root / CHECKS_FILE]
    for probe in probes:
        if probe.is_file():
            try:
                data = json.loads(probe.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                return {}
            return data if isinstance(data, dict) else {}
    return {}


def optional_check(checks: dict, key: str) -> dict | None:
    """Return the declared optional check `key`, or None when undeclared."""
    optional = checks.get("optional")
    entry = optional.get(key) if isinstance(optional, dict) else None
    if isinstance(entry, dict) and isinstance(entry.get("tool"), str):
        return entry
    return None


def reconfigure_stdio():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="backslashreplace")
        except Exception:
            pass


def resolve(name: str, skill_root: Path | None) -> Path | None:
    """Locate a sibling script beside this file or under the skill root."""
    here = Path(__file__).resolve().parent / name
    if here.is_file():
        return here
    if skill_root is not None:
        for probe in (skill_root / "scripts" / name, skill_root / name):
            if probe.is_file():
                return probe
    return None


def rule_path(relative: str, skill_root: Path | None) -> Path | None:
    """Resolve a rule file - in place it sits next to scripts/, copied it
    needs the skill root."""
    for base in (Path(__file__).resolve().parent.parent, skill_root):
        if base is None:
            continue
        probe = base / relative
        if probe.is_file():
            return probe
    return None


def document_config(target: Path, skill_root: Path | None) -> dict:
    """Load the document's configuration file through validate-document's
    loader, keeping the key format single-sourced."""
    script = resolve("validate-document.py", skill_root)
    if script is None:
        return {}
    spec = importlib.util.spec_from_file_location("vd", script)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    config, _ = module.load_config(str(target))
    return config if isinstance(config, dict) else {}


SENTENCE_LAYOUT_MODES = {
    "paragraphs": "--paragraphs",
    "separated": "--paragraphs",
    "flow": "--flow",
    "flowing": "--flow",
    "packed": "--flow",
}


def run(script: Path, args: list[str], cwd: Path) -> tuple[int, str]:
    result = subprocess.run(
        [sys.executable, str(script), *args],
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        cwd=cwd,
        timeout=120,
    )
    return result.returncode, (result.stdout or "").strip()


def report(label: str, code: int | None, output: str, gated: bool) -> int:
    """Print one consolidated line plus detail lines on failure.

    Returns 1 when a gated check reported findings.
    """
    if code is None:
        print(f"SKIP {label} - tool not found")
        return 0
    first = output.split("\n", 1)[0] if output else ""
    detail = output.split("\n", 1)[1] if "\n" in output else ""
    if code == 0:
        print(f"PASS {label}" + (f" - {first}" if first.startswith("WARN") else ""))
        return 0
    verdict = "FAIL" if gated else "NOTE"
    print(f"{verdict} {label}" + (f" - {first}" if first else ""))
    if detail:
        detail_lines = detail.split("\n")
        for line in detail_lines[:12]:
            print(f"    {line}")
        if len(detail_lines) > 12:
            print(f"    ... {len(detail_lines) - 12} more finding(s)")
    return 1 if gated else 0


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file", type=Path, help="document to check")
    parser.add_argument("--width", type=int, default=None)
    parser.add_argument("--payload-markdown", action="store_true")
    parser.add_argument("--layout", choices=("wrap", "unwrap"), default=None,
                        help="gate on the reflow check matching this convention")
    parser.add_argument("--split", action="store_true",
                        help="also run split-sentences --check")
    parser.add_argument("--polish", action="store_true",
                        help="also run the declared `polish` lint with its "
                             "rule tables")
    parser.add_argument("--english", action="store_true",
                        help="also run the declared `english` lint with its "
                             "rule tables")
    parser.add_argument("--german", action="store_true",
                        help="also run the declared `german` lint with its "
                             "rule tables")
    parser.add_argument("--french", action="store_true",
                        help="also run the declared `french` lint with its "
                             "rule tables")
    parser.add_argument("--spanish", action="store_true",
                        help="also run the declared `spanish` lint with its "
                             "rule tables")
    parser.add_argument("--consistency", action="store_true",
                        help="also run the declared `consistency` check for "
                             "internal references and terminology drift")
    parser.add_argument("--type", dest="type_arg", default=None,
                        help="type slug or path for the declared `sections` "
                             "check")
    parser.add_argument("--language", default=None,
                        help="language code or path for localized sections")
    parser.add_argument("--baseline", type=Path, default=None,
                        help="baseline file for diff-content.py")
    parser.add_argument("--normalize-chars", action="store_true",
                        help="pass --normalize-chars to diff-content.py")
    parser.add_argument("--parity", type=Path, default=None, metavar="SOURCE",
                        help="source document for the declared `parity` "
                             "structural diff")
    parser.add_argument("--terms", type=Path, action="append", default=[],
                        metavar="GLOSSARY",
                        help="glossary file for the parity check's concordance "
                             "hints and expected-translation seeding "
                             "(repeatable)")
    parser.add_argument("--expect-map", type=Path, action="append",
                        default=[], metavar="FILE",
                        help="declared SRC -> TGT translation map for "
                             "the parity check (repeatable)")
    parser.add_argument("--eol", choices=("lf", "crlf"), default=None,
                        help="declared line-ending convention forwarded "
                             "to the parity check")
    parser.add_argument("--title-agreement", action="store_true",
                        help="also run the declared `titles` check for "
                             "summary-table/heading title parity")
    parser.add_argument("--skill-root", type=Path, default=None)
    parser.add_argument("--gated-only", action="store_true",
                        help="skip checks that cannot gate - encoding report "
                             "and the advisory reflow directions")
    parser.add_argument("--exclude", action="append", default=[], metavar="NAME",
                        help="directory mode: skip files whose path has a "
                             "component with this name (repeatable)")
    args = parser.parse_args(argv)

    skill_root = args.skill_root
    if skill_root is None:
        declared_env = load_checks().get("root_env")
        for name in (declared_env, GENERIC_ROOT_ENV):
            if isinstance(name, str) and os.environ.get(name):
                skill_root = Path(os.environ[name])
                break
    checks = load_checks(skill_root)
    # Tools run with the document's folder as cwd, so path arguments given
    # relative to the caller resolve here, before any tool runs.
    if skill_root is not None:
        skill_root = skill_root.resolve()
    if args.baseline is not None:
        args.baseline = args.baseline.resolve()
    args.terms = [p.resolve() for p in args.terms]
    args.expect_map = [p.resolve() for p in args.expect_map]
    for name in ("type_arg", "language"):
        value = getattr(args, name)
        if value and Path(value).exists():
            setattr(args, name, str(Path(value).resolve()))
    if args.file.is_dir():
        excluded = set(args.exclude)
        targets = sorted(
            p for p in args.file.rglob("*.md")
            if ".git" not in p.parts and "work" not in p.parts
            and not p.name.startswith(".")
            and not excluded.intersection(p.relative_to(args.file).parts))
    elif args.file.is_file():
        targets = [args.file]
    else:
        print(f"ERROR document not found: {args.file}")
        return 1
    if not targets:
        print(f"ERROR no .md documents under: {args.file}")
        return 1
    grand = 0
    for target in targets:
        grand += check_one(target, args, skill_root, checks)
    if len(targets) > 1:
        print(f"check-document: {len(targets)} file(s) - "
              f"{'PASS' if not grand else 'FAIL'} "
              f"({grand} gated finding(s))")
    return 1 if grand else 0


def run_optional(key: str, checks: dict, skill_root, cwd: Path,
                 tool_args: list[str], label: str | None = None,
                 rule_args: bool = False) -> int:
    """Run the declared optional check `key`, labelled by its tool's stem.
    SKIP when undeclared or absent."""
    entry = optional_check(checks, key)
    if entry is None:
        print(f"SKIP {label or key} - not declared by this skill")
        return 0
    label = label or Path(entry["tool"]).stem
    script = resolve(entry["tool"], skill_root)
    if script is None:
        print(f"SKIP {label} - tool not found")
        return 0
    extra = []
    if rule_args:
        rules = entry.get("rules") if isinstance(entry.get("rules"), list) else []
        resolved = [rule_path(r, skill_root) for r in rules if isinstance(r, str)]
        extra = [a for r in resolved if r for a in ("--rules", str(r))]
    code, output = run(script, [*tool_args[:1], *extra, *tool_args[1:]], cwd)
    return report(label, code, output, gated=True)


def check_one(target: Path, args, skill_root, checks: dict) -> int:
    """Run the standard battery on one document; return its gated count."""
    cwd = target.resolve().parent
    payload = ["--payload-markdown"] if args.payload_markdown else []
    width = ["--width", str(args.width)] if args.width else []
    doc = str(target.resolve())
    failures = 0
    print(f"check-document: {target}")

    script = resolve("detect-encoding.py", skill_root)
    if args.gated_only:
        pass
    elif script is None:
        print("SKIP detect-encoding - tool not found")
    else:
        code, output = run(script, [doc], cwd)
        first = output.split("\n", 1)[0] if output else ""
        print(f"INFO detect-encoding - {first}")

    script = resolve("validate-document.py", skill_root)
    if script is None:
        print("SKIP validate-document - tool not found")
    else:
        code, output = run(script, [doc, *width, *payload], cwd)
        failures += report("validate-document", code, output, gated=True)

    script = resolve("format-table.py", skill_root)
    if script is None:
        print("SKIP format-table - tool not found")
    else:
        code, output = run(script, [doc, "--check", *payload], cwd)
        failures += report("format-table --check", code, output, gated=True)

    script = resolve("align-comments.py", skill_root)
    if script is None:
        print("SKIP align-comments - tool not found")
    else:
        code, output = run(script, [doc, "--check", *payload], cwd)
        failures += report("align-comments --check", code, output, gated=True)

    script = resolve("reflow-prose.py", skill_root)
    if script is None:
        print("SKIP reflow-prose - tool not found")
    else:
        for direction in ("wrap", "unwrap"):
            gated = args.layout == direction
            if args.gated_only and not gated:
                continue
            code, output = run(script, [doc, f"--{direction}", "--check",
                                        *width, *payload], cwd)
            failures += report(f"reflow-prose --{direction} --check",
                               code, output, gated=gated)

    if args.split:
        script = resolve("split-sentences.py", skill_root)
        if script is None:
            print("SKIP split-sentences - tool not found")
        else:
            layout = document_config(target, skill_root).get("sentence_layout")
            mode = SENTENCE_LAYOUT_MODES.get(str(layout))
            split_args = [doc, "--check", *payload]
            if mode:
                split_args.append(mode)
            code, output = run(script, split_args, cwd)
            label = "split-sentences --check" if not mode \
                else f"split-sentences {mode} --check"
            failures += report(label, code, output, gated=True)

    if args.polish:
        failures += run_optional("polish", checks, skill_root, cwd, [doc],
                                 rule_args=True)

    if args.english:
        failures += run_optional("english", checks, skill_root, cwd,
                                 [doc, *payload], rule_args=True)

    if args.german:
        failures += run_optional("german", checks, skill_root, cwd,
                                 [doc, *payload], rule_args=True)

    if args.french:
        failures += run_optional("french", checks, skill_root, cwd,
                                 [doc, *payload], rule_args=True)

    if args.spanish:
        failures += run_optional("spanish", checks, skill_root, cwd,
                                 [doc, *payload], rule_args=True)

    if args.consistency:
        failures += run_optional("consistency", checks, skill_root, cwd,
                                 [doc, *payload])

    if args.type_arg:
        section_args = [doc, "--type", args.type_arg]
        if args.language:
            section_args += ["--language", args.language]
        failures += run_optional("sections", checks, skill_root, cwd,
                                 [*section_args, *payload])

    if args.baseline:
        script = resolve("diff-content.py", skill_root)
        if script is None:
            print("SKIP diff-content - tool not found")
        else:
            diff_args = [doc, "--baseline", str(args.baseline)]
            if args.normalize_chars:
                diff_args.append("--normalize-chars")
            code, output = run(script, diff_args, cwd)
            failures += report("diff-content", code, output, gated=True)

    if args.parity:
        parity_args = [str(args.parity.resolve()), doc]
        for glossary in args.terms:
            parity_args += ["--terms", str(glossary)]
        for expect_map in args.expect_map:
            parity_args += ["--expect-map", str(expect_map)]
        if args.eol:
            parity_args += ["--eol", args.eol]
        failures += run_optional("parity", checks, skill_root, cwd, parity_args)

    if args.title_agreement:
        failures += run_optional("titles", checks, skill_root, cwd, [doc])

    print(f"check-document: {'PASS' if not failures else 'FAIL'} "
          f"({failures} gated check(s) reporting)")
    fixer = checks.get("fixer")
    if failures and isinstance(fixer, str) and resolve(fixer, skill_root):
        print(f"note: {fixer} repairs the mechanical finding classes")
    return failures


if __name__ == "__main__":
    reconfigure_stdio()
    sys.exit(main(sys.argv[1:]))
