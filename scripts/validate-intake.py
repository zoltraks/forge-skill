#!/usr/bin/env python3
"""Validate a JSON intake parameter document against the exchange contract.

The contract lives in process/json-exchange.md: top-level shape, parameter
key order, types, menu shape, when-references, and default rules. The
emission procedure requires this check before a document is presented, so
every session emits the same shape instead of a re-invented one.

Usage:
  python3 scripts/validate-intake.py <document.json>
  python3 scripts/validate-intake.py -          (reads stdin)

Exit statuses: 0 = PASS, 1 = issues found or unparseable input,
2 = usage error.
"""

from __future__ import annotations

import json
import re
import sys

TOP_KEYS = {"description", "target", "task", "date", "time", "intake"}
KEY_ORDER = ["id", "question", "answer", "description", "when", "type", "menu", "open", "default"]
TYPES = {"choice", "selection", "text"}
KEBAB = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
DATE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
TIME = re.compile(r"^\d{2}:\d{2}:\d{2}")
WHEN_REF = re.compile(r"\b([a-z][a-z0-9]*(?:-[a-z0-9]+)*)\s+is\b")


def issues_in(doc: object) -> list[str]:
    out: list[str] = []
    if not isinstance(doc, dict):
        return ["top level is not an object"]
    unknown = sorted(set(doc) - TOP_KEYS)
    if unknown:
        out.append(f"unknown top-level key(s): {', '.join(unknown)}")
    intake = doc.get("intake")
    if not isinstance(intake, list):
        out.append("intake is missing or not an array")
        return out
    if "date" in doc and not DATE.match(str(doc["date"])):
        out.append("date is not YYYY-MM-DD")
    if "time" in doc and not TIME.match(str(doc["time"])):
        out.append("time is not hh:mm:ss plus timezone offset")
    seen: set[str] = set()
    for i, param in enumerate(intake):
        where = f"intake[{i}]"
        if not isinstance(param, dict):
            out.append(f"{where}: not an object")
            continue
        pid = param.get("id", f"#{i}")
        where = f"intake[{i}] {pid!r}"
        keys = list(param)
        order = [k for k in keys if k in KEY_ORDER]
        if order != sorted(order, key=KEY_ORDER.index):
            out.append(f"{where}: key order is not the contract order")
        for k in keys:
            if k not in KEY_ORDER:
                out.append(f"{where}: unknown key {k!r}")
        if keys and keys[-1] != "default" and "default" in param:
            out.append(f"{where}: default is not the last key")
        if not isinstance(pid, str) or not KEBAB.match(pid):
            out.append(f"{where}: id is not kebab-case")
        elif pid in seen:
            out.append(f"{where}: duplicate id")
        seen.add(pid) if isinstance(pid, str) else None
        for required in ("question", "answer", "description", "type"):
            if required not in param:
                out.append(f"{where}: missing {required}")
        answer = param.get("answer")
        ptype = param.get("type")
        if ptype not in TYPES:
            if "type" in param:
                out.append(f"{where}: type is not choice, selection, or text")
        else:
            want_empty = [] if ptype == "selection" else ""
            if answer != want_empty and answer not in ("", []):
                out.append(f"{where}: answer is not the empty reply slot")
        menu = param.get("menu")
        if ptype in ("choice", "selection"):
            if not isinstance(menu, dict) or not menu:
                out.append(f"{where}: menu missing or not an object for {ptype}")
                menu = None
        elif ptype == "text" and "menu" in param:
            out.append(f"{where}: text parameter carries a menu")
        cancel_letter = None
        if isinstance(menu, dict) and menu:
            letters = list(menu)
            if any(len(l) != 1 or not l.isupper() for l in letters):
                out.append(f"{where}: menu keys are not single uppercase letters")
            cancel_positions = [i for i, l in enumerate(letters) if str(menu[l]).lower().startswith("cancel")]
            if cancel_positions:
                if cancel_positions[0] != len(letters) - 1:
                    out.append(f"{where}: cancel entry is not last")
                else:
                    cancel_letter = letters[-1]
            if ptype == "choice" and not any("(recommended)" in str(v) for v in menu.values()):
                out.append(f"{where}: no menu option carries (recommended)")
        if "when" in param:
            for ref in WHEN_REF.findall(str(param["when"])):
                if ref not in seen:
                    out.append(f"{where}: when references {ref!r}, not an earlier parameter")
        if "default" in param and isinstance(menu, dict) and menu:
            default = param["default"]
            letters = default if isinstance(default, list) else [default]
            if ptype in ("choice", "selection"):
                for letter in letters:
                    if letter not in menu:
                        out.append(f"{where}: default {letter!r} is not a menu letter")
                    elif letter == cancel_letter:
                        out.append(f"{where}: default is the cancel entry")
            if ptype == "selection" and not isinstance(default, list):
                out.append(f"{where}: selection default is not an array of letters")
        if "open" in param and not isinstance(param["open"], bool):
            out.append(f"{where}: open is not a boolean")
    return out


def main() -> int:
    if len(sys.argv) != 2:
        print(__doc__.strip().splitlines()[0], file=sys.stderr)
        print("usage: python3 scripts/validate-intake.py <document.json> | -", file=sys.stderr)
        return 2
    raw = sys.stdin.read() if sys.argv[1] == "-" else None
    if raw is None:
        try:
            raw = open(sys.argv[1], encoding="utf-8").read()
        except OSError as exc:
            print(f"FAIL cannot read {sys.argv[1]}: {exc}")
            return 1
    fence = re.search(r"```json\s*(.*?)```", raw, re.S)
    if fence:
        raw = fence.group(1)
    try:
        doc = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"FAIL input is not valid JSON: {exc}")
        return 1
    issues = issues_in(doc)
    if issues:
        print(f"FAIL {len(issues)} issue(s) found")
        for issue in issues:
            print(f"  FAIL {issue}")
        return 1
    print("PASS intake document conforms to the exchange contract")
    return 0


if __name__ == "__main__":
    sys.exit(main())
