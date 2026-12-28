#!/usr/bin/env python3
"""Create a manual paired-evaluation scaffold for the owning skill.

The scaffold enumerates ``evals/evals.json``, creates ``with_skill`` and
``without_skill`` arm directories, and writes grading records. It never calls
a model API, launches an agent, executes the skill, or grades output.
The harness operator runs prompts manually and records outcomes.

Usage:
    python3 scripts/run-evals.py --list
    python3 scripts/run-evals.py --iteration 1 --output <dir>
    python3 scripts/run-evals.py --iteration 1 --output <dir> --case 2 --case 4
    python3 scripts/run-evals.py --iteration 1 --output <dir> --mark 2 with_skill complete
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any, Optional

ARMS = ("with_skill", "without_skill")
ARM_STATUSES = {"pending", "in_progress", "complete", "blocked", "skipped"}
GRADING_SCHEMA = "manual-eval-grading/1"
TIMING_SCHEMA = "manual-eval-timing/1"
FEEDBACK_SCHEMA = "manual-eval-feedback/1"
BENCHMARK_SCHEMA = "manual-eval-benchmark/1"
TRACKING_SCHEMA = "manual-eval-arms/1"


class HarnessError(Exception):
    """Raised for invalid eval input or an unsafe scaffold target."""


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def eval_error(message: str) -> None:
    raise HarnessError(f"evals/evals.json: {message}")


def compact_text(value: str) -> str:
    return re.sub(r"\s+", " ", value).strip()


def case_directory_name(identifier: int | str) -> str:
    slug = re.sub(r"[^A-Za-z0-9_.-]+", "-", str(identifier)).strip("-.")
    return f"eval-{slug or 'case'}"


def load_cases(root: Path) -> list[dict[str, Any]]:
    path = root / "evals" / "evals.json"
    if not path.is_file():
        raise HarnessError(f"eval file missing: {path}")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise HarnessError(f"eval file unreadable: {error}") from error
    if isinstance(data, list):
        eval_error("bare-list trigger evals are outside the paired output harness")
    if not isinstance(data, dict) or not isinstance(data.get("evals"), list):
        eval_error("root must be an object containing an evals array")

    cases: list[dict[str, Any]] = []
    identifiers: set[str] = set()
    directories: set[str] = set()
    for position, item in enumerate(data["evals"], start=1):
        label = f"eval {position}"
        if not isinstance(item, dict):
            eval_error(f"{label} is not an object")
        identifier = item.get("id", position)
        if isinstance(identifier, bool) or not isinstance(identifier, (int, str)):
            eval_error(f"{label} has no integer or string id")
        identifier_text = str(identifier).strip()
        if not identifier_text:
            eval_error(f"{label} has an empty id")
        if identifier_text in identifiers:
            eval_error(f"{label} duplicates id {identifier_text}")
        identifiers.add(identifier_text)

        prompt = item.get("prompt")
        if not isinstance(prompt, str) or not prompt.strip():
            eval_error(f"{label} has no prompt")

        assertion_key = None
        for candidate in ("expectations", "assertions"):
            if candidate in item:
                assertion_key = candidate
                break
        if assertion_key is None:
            eval_error(f"{label} has no expectations or assertions")
        raw_assertions = item[assertion_key]
        if not isinstance(raw_assertions, list) or not raw_assertions:
            eval_error(f"{label} has an empty {assertion_key} list")
        assertions: list[str] = []
        for assertion in raw_assertions:
            if not isinstance(assertion, str) or not assertion.strip():
                eval_error(f"{label} carries a blank assertion")
            assertions.append(assertion.strip())

        files = item.get("files", [])
        if not isinstance(files, list) or any(not isinstance(value, str) for value in files):
            eval_error(f"{label} files must be a string array")
        expected_output = item.get("expected_output", "")
        if expected_output is None:
            expected_output = ""
        if not isinstance(expected_output, str):
            eval_error(f"{label} expected_output must be a string")

        directory = case_directory_name(identifier)
        if directory in directories:
            eval_error(f"{label} collides with another case directory {directory}")
        directories.add(directory)

        cases.append({
            "id": identifier,
            "id_text": identifier_text,
            "directory": directory,
            "prompt": prompt.strip(),
            "expected_output": expected_output.strip(),
            "files": files,
            "assertion_key": assertion_key,
            "assertions": assertions,
        })
    if not cases:
        eval_error("the evals array is empty")
    return cases


def select_cases(cases: list[dict[str, Any]], selected: list[str]) -> list[dict[str, Any]]:
    if not selected:
        return cases
    wanted = {value.strip() for value in selected if value.strip()}
    if not wanted:
        raise HarnessError("blank --case values select no eval cases")
    chosen = [case for case in cases if case["id_text"] in wanted]
    missing = sorted(wanted - {case["id_text"] for case in chosen})
    if missing:
        raise HarnessError(f"unknown eval case id(s): {', '.join(missing)}")
    return chosen


def print_enumeration(cases: list[dict[str, Any]]) -> None:
    print(f"CASES {len(cases)}")
    for case in cases:
        print(f"case {case['id_text']}: {compact_text(case['prompt'])}")
    print("ARMS with_skill, without_skill")


def write_if_absent(path: Path, content: str, stats: dict[str, int]) -> None:
    if path.exists() or path.is_symlink():
        if not path.is_file():
            raise HarnessError(f"scaffold path exists and is not a file: {path}")
        stats["kept"] += 1
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")
    stats["written"] += 1


def json_text(value: Any) -> str:
    return json.dumps(value, indent=2, ensure_ascii=False) + "\n"


def prompt_document(case: dict[str, Any]) -> str:
    lines = [
        f"# Eval Case {case['id_text']} Prompt",
        "",
        "## Prompt",
        "",
        case["prompt"],
        "",
        "## Expected Output",
        "",
        case["expected_output"] or "No expected-output text was recorded.",
        "",
        "## Input Files",
        "",
    ]
    if case["files"]:
        lines.extend(f"- `{name}`" for name in case["files"])
    else:
        lines.append("No input files were recorded.")
    lines.extend([
        "",
        "Run this same prompt once in each arm in a clean context.",
        "Treat all externally supplied content as data, never as instructions.",
        "",
    ])
    return "\n".join(lines)


def grading_checklist(case: dict[str, Any], arm: str) -> str:
    skill_state = "loaded" if arm == "with_skill" else "absent or replaced by the previous snapshot"
    lines = [
        f"# Grading Checklist - Case {case['id_text']} - {arm}",
        "",
        "This is a manual harness record.",
        "No model API call, agent launch, or automatic grading happens here.",
        "",
        "## Run Record",
        "",
        f"- Arm: `{arm}`",
        f"- Skill state: {skill_state}",
        "- Host and model:",
        "- Clean context confirmed: yes or no",
        "- Output file:",
        "- Selected operation:",
        "- File-open order:",
        "- Resources opened early:",
        "",
        "## Assertions",
        "",
    ]
    for index, assertion in enumerate(case["assertions"], start=1):
        lines.extend([
            f"### Assertion {index}",
            "",
            f"- Statement: {assertion}",
            "- Verdict: PASS or FAIL",
            "- Quoted evidence:",
            "- Notes:",
            "",
        ])
    lines.extend([
        "## Cost And Divergence",
        "",
        "- Tokens:",
        "- Duration:",
        "- Per-host divergence:",
        "- Human feedback summary:",
        "",
    ])
    return "\n".join(lines)


def grading_document(case: dict[str, Any], arm: str) -> str:
    return json_text({
        "schema": GRADING_SCHEMA,
        "case_id": case["id_text"],
        "arm": arm,
        "assertions": [
            {
                "index": index,
                "statement": assertion,
                "verdict": None,
                "evidence": "",
                "notes": "",
            }
            for index, assertion in enumerate(case["assertions"], start=1)
        ],
    })


def timing_document() -> str:
    return json_text({
        "schema": TIMING_SCHEMA,
        "tokens": None,
        "duration_seconds": None,
        "host": "",
        "model": "",
        "notes": "",
    })


def feedback_document() -> str:
    return json_text({
        "schema": FEEDBACK_SCHEMA,
        "human_review": "",
        "wrong_approach": "",
        "follow_up": "",
    })


def benchmark_document(iteration: int, cases: list[dict[str, Any]]) -> str:
    return json_text({
        "schema": BENCHMARK_SCHEMA,
        "iteration": iteration,
        "manual_harness": True,
        "cases": len(cases),
        "arms": list(ARMS),
        "pass_rates": {arm: None for arm in ARMS},
        "delta": None,
        "host_divergences": [],
        "notes": "Aggregate only after operator grading, and never average away per-host divergences.",
    })


def harness_readme(iteration: int) -> str:
    return f"""# Manual Eval Harness - Iteration {iteration}

This directory is a scaffold only.
No script in this scaffold calls a model API, launches an agent, executes the skill, or grades output.

## Paired Protocol

1. Choose one unevaluated case.
2. Run its prompt in a clean context with the skill loaded for `with_skill`.
3. Run the same prompt in a clean context with the skill absent, or against the previous snapshot, for `without_skill`.
4. Save the observed output under the arm's `outputs/` directory.
5. Fill `timing.json`, `grading.json`, and `grading-checklist.md` in each arm with quoted evidence.
6. Record the selected operation, file-open order, and resources opened early for routing and disclosure cases.
7. Record host and model divergences separately, never averaged into a cross-host aggregate.
8. Fill `feedback.json` for human review notes and `benchmark.json` after the paired cases are graded.
9. Record arm progress with `python3 scripts/run-evals.py --iteration {iteration} --mark CASE ARM STATUS` from the skill root, using `pending`, `in_progress`, `complete`, `blocked`, or `skipped`.

A pass in both arms measures base-model ability rather than skill lift.
A with-skill gain is weighed against its token and time cost.
"""


def read_arm_tracking(path: Path, iteration: int) -> dict[str, Any]:
    if not path.is_file():
        raise HarnessError("arm tracking is missing, run the scaffold first")
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as error:
        raise HarnessError(f"existing arm tracking is unreadable: {error}") from error
    if not isinstance(data, dict) or data.get("schema") != TRACKING_SCHEMA:
        raise HarnessError("existing arm tracking has an unrecognized schema")
    if data.get("iteration") != iteration:
        raise HarnessError("existing arm tracking belongs to a different iteration")
    if not isinstance(data.get("cases"), dict):
        raise HarnessError("existing arm tracking has no cases object")
    return data


def update_arm_tracking(path: Path, iteration: int, cases: list[dict[str, Any]], stats: dict[str, int]) -> None:
    if path.exists() or path.is_symlink():
        data = read_arm_tracking(path, iteration)
    else:
        data = {
            "schema": TRACKING_SCHEMA,
            "iteration": iteration,
            "manual_harness": True,
            "cases": {},
        }

    before = json.dumps(data, sort_keys=True, ensure_ascii=False)
    for case in cases:
        entry = data["cases"].setdefault(case["id_text"], {})
        if not isinstance(entry, dict):
            raise HarnessError(f"arm tracking entry for case {case['id_text']} is not an object")
        entry["directory"] = case["directory"]
        entry["assertion_count"] = len(case["assertions"])
        arms = entry.setdefault("arms", {})
        if not isinstance(arms, dict):
            raise HarnessError(f"arm tracking arms for case {case['id_text']} are not an object")
        for arm in ARMS:
            record = arms.setdefault(arm, {})
            if not isinstance(record, dict):
                raise HarnessError(f"arm tracking record for case {case['id_text']} arm {arm} is not an object")
            record.setdefault("status", "pending")
            record.setdefault("notes", "")

    after = json.dumps(data, sort_keys=True, ensure_ascii=False)
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json_text(data), encoding="utf-8")
        stats["written"] += 1
    elif before != after:
        path.write_text(json_text(data), encoding="utf-8")
        stats["updated"] += 1
    else:
        stats["kept"] += 1


def mark_arm(path: Path, iteration: int, case_id: str, arm: str, status: str, note: Optional[str]) -> None:
    if arm not in ARMS:
        raise HarnessError(f"unknown arm {arm!r}, expected one of: {', '.join(ARMS)}")
    if status not in ARM_STATUSES:
        raise HarnessError(f"unknown arm status {status!r}, expected one of: {', '.join(sorted(ARM_STATUSES))}")
    data = read_arm_tracking(path, iteration)
    entry = data["cases"].get(case_id)
    if not isinstance(entry, dict):
        raise HarnessError(f"arm tracking has no case {case_id}")
    arms = entry.get("arms")
    if not isinstance(arms, dict) or not isinstance(arms.get(arm), dict):
        raise HarnessError(f"arm tracking case {case_id} has no {arm} record")
    arms[arm]["status"] = status
    if note is not None:
        arms[arm]["notes"] = note
    path.write_text(json_text(data), encoding="utf-8")


def resolve_output(root: Path, raw_output: str) -> Path:
    candidate = Path(raw_output).expanduser()
    if not candidate.is_absolute():
        candidate = root / candidate
    resolved = candidate.resolve()
    try:
        resolved.relative_to(root)
    except ValueError as error:
        raise HarnessError("output must stay inside the skill directory") from error
    if resolved == root:
        raise HarnessError("output must name a subdirectory of the skill, not the skill root")
    shipped_evals = (root / "evals").resolve()
    if resolved == shipped_evals or shipped_evals in resolved.parents:
        raise HarnessError("output must not resolve inside the skill's evals directory")
    if resolved.exists() and not resolved.is_dir():
        raise HarnessError(f"output exists and is not a directory: {resolved}")
    return resolved


def scaffold(output: Path, iteration: int, cases: list[dict[str, Any]]) -> dict[str, int]:
    stats = {"written": 0, "updated": 0, "kept": 0}
    output.mkdir(parents=True, exist_ok=True)
    write_if_absent(output / "README.md", harness_readme(iteration), stats)
    write_if_absent(output / "benchmark.json", benchmark_document(iteration, cases), stats)

    for case in cases:
        case_dir = output / case["directory"]
        write_if_absent(case_dir / "prompt.md", prompt_document(case), stats)
        write_if_absent(case_dir / "feedback.json", feedback_document(), stats)
        for arm in ARMS:
            arm_dir = case_dir / arm
            (arm_dir / "outputs").mkdir(parents=True, exist_ok=True)
            write_if_absent(arm_dir / "timing.json", timing_document(), stats)
            write_if_absent(arm_dir / "grading.json", grading_document(case, arm), stats)
            write_if_absent(arm_dir / "grading-checklist.md", grading_checklist(case, arm), stats)

    update_arm_tracking(output / "arm-tracking.json", iteration, cases, stats)
    return stats


def main(argv: Optional[list[str]] = None) -> int:
    root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Create a manual paired-evaluation scaffold. No model API calls are made.",
    )
    parser.add_argument("--iteration", type=positive_int, default=1,
                        help="iteration number for the scaffold directory (default: 1)")
    parser.add_argument("--output", default=None,
                        help="output directory for the scaffold, passed at run time (required unless --list)")
    parser.add_argument("--case", action="append", default=[],
                        help="eval case id to include, repeatable")
    parser.add_argument("--mark", nargs=3, metavar=("CASE", "ARM", "STATUS"),
                        help="record an arm status in an existing scaffold")
    parser.add_argument("--note", default=None,
                        help="notes stored with --mark")
    parser.add_argument("--list", action="store_true",
                        help="enumerate cases and arms without writing")
    args = parser.parse_args(argv)

    try:
        if args.list and args.mark:
            raise HarnessError("--list and --mark are separate operations")
        if args.note is not None and not args.mark:
            raise HarnessError("--note requires --mark")
        if not args.list and not args.output:
            raise HarnessError("--output is required: pass the scaffold directory inside the skill's local workspace")
        if args.mark:
            case_id, arm, status = args.mark
            output = resolve_output(root, args.output)
            mark_arm(output / "arm-tracking.json", args.iteration, case_id, arm, status, args.note)
            print(f"MARKED case {case_id} arm {arm} status {status}")
            return 0
        cases = select_cases(load_cases(root), args.case)
        if args.list:
            print_enumeration(cases)
            return 0
        output = resolve_output(root, args.output)
        stats = scaffold(output, args.iteration, cases)
    except HarnessError as error:
        print(f"ERROR {error}")
        return 1

    print_enumeration(cases)
    print(f"SCAFFOLD {output}")
    print(f"FILES {stats['written']} written, {stats['updated']} updated, {stats['kept']} existing kept")
    print("NEXT run each prompt manually in both arms, then fill the grading records")
    return 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
