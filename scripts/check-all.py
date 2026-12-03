#!/usr/bin/env python3
"""Run a skill's configured check-only validation suite.

The suite is declared in ``scripts/check-all.json`` so the engine can stay
byte-identical across members while legitimate member policy stays in data.
It runs local validation only: no network access, no updates, and no
repository mutation. File-scoped editorial tools still run per edited file.

Usage: python3 scripts/check-all.py [skill-directory] [--authoring]

Configuration shape::

    {
      "version": 1,
      "timeout_seconds": 600,
      "output_lines": 5,
      "exclude": ["assets"],
      "orchestration": {"args": ["--authoring"], "timeout_seconds": 900},
      "steps": [
        {
          "label": "validate skill",
          "command": ["{python}", "{scripts}/validate-skill.py", "{root}"],
          "cwd": "root",
          "requires": ["{scripts}/validate-skill.py"],
          "optional": false,
          "authoring_only": false,
          "authoring_args": ["--authoring"],
          "exclude": ["examples"],
          "timeout_seconds": 300
        }
      ]
    }

Command placeholders are ``{python}``, ``{scripts}``, ``{root}``,
``{config}``, ``{authoring_args}``, and ``{exclude_args}``. The final two
expand to zero or more argv tokens. ``cwd`` defaults to ``root`` and may be
``root``, ``script``, ``config``, or a relative path inside the skill root.

Exit statuses: 0 = every selected step passed or reported SKIP,
1 = at least one step failed, 2 = usage or configuration error.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from pathlib import Path
from typing import Optional

DEFAULT_TIMEOUT = 600.0
DEFAULT_OUTPUT_LINES = 5
CONFIG_VERSION = 1


class ConfigError(ValueError):
    """Raised when the JSON suite description is invalid."""


def positive_float(value: str) -> float:
    try:
        number = float(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be a number") from exc
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def positive_int(value: str) -> int:
    try:
        number = int(value)
    except ValueError as exc:
        raise argparse.ArgumentTypeError("must be an integer") from exc
    if number <= 0:
        raise argparse.ArgumentTypeError("must be greater than zero")
    return number


def load_config(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError as exc:
        raise ConfigError(f"configuration missing: {path}") from exc
    except json.JSONDecodeError as exc:
        raise ConfigError(f"configuration is not valid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise ConfigError("configuration root must be an object")
    if data.get("version") != CONFIG_VERSION:
        raise ConfigError(f"configuration version must be {CONFIG_VERSION}")
    steps = data.get("steps")
    if not isinstance(steps, list) or not steps:
        raise ConfigError("configuration must contain a nonempty steps array")
    labels: set[str] = set()
    for index, step in enumerate(steps, start=1):
        if not isinstance(step, dict):
            raise ConfigError(f"step {index} must be an object")
        label = step.get("label")
        if not isinstance(label, str) or not label.strip():
            raise ConfigError(f"step {index} has no label")
        if label in labels:
            raise ConfigError(f"duplicate step label: {label}")
        labels.add(label)
        command = step.get("command")
        if not isinstance(command, list) or not command or any(
            not isinstance(part, str) or not part for part in command
        ):
            raise ConfigError(f"step {label} must carry a nonempty command array")
        for key in ("optional", "authoring_only", "skip_output"):
            if key in step and not isinstance(step[key], bool):
                raise ConfigError(f"step {label} field {key} must be boolean")
        for key in ("requires", "authoring_args", "exclude"):
            if key in step and (
                not isinstance(step[key], list)
                or any(not isinstance(part, str) or not part for part in step[key])
            ):
                raise ConfigError(f"step {label} field {key} must be a string array")
    if "skip_output" in data and not isinstance(data["skip_output"], bool):
        raise ConfigError("configuration field skip_output must be boolean")
    for key in ("exclude",):
        if key in data and (
            not isinstance(data[key], list)
            or any(not isinstance(part, str) or not part for part in data[key])
        ):
            raise ConfigError(f"configuration field {key} must be a string array")
    return data


def timeout_for(config: dict, step: dict, override: Optional[float]) -> float:
    if override is not None:
        return override
    value = step.get("timeout_seconds", config.get("timeout_seconds", DEFAULT_TIMEOUT))
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ConfigError(f"step {step.get('label')} timeout_seconds must be a number") from exc
    if number <= 0:
        raise ConfigError(f"step {step.get('label')} timeout_seconds must be greater than zero")
    return number


def output_limit(config: dict, override: Optional[int]) -> int:
    if override is not None:
        return override
    value = config.get("output_lines", DEFAULT_OUTPUT_LINES)
    if not isinstance(value, int) or value <= 0:
        raise ConfigError("output_lines must be a positive integer")
    return value


def simple_expansions(root: Path, scripts: Path, config_path: Path) -> dict[str, str]:
    return {
        "{python}": sys.executable,
        "{scripts}": str(scripts),
        "{root}": str(root),
        "{target}": str(root),
        "{config}": str(config_path),
    }


def exclusions(config: dict, step: dict) -> list[str]:
    values = list(config.get("exclude", []))
    values.extend(step.get("exclude", []))
    return list(dict.fromkeys(values))


def expand_command(
    raw_command: list[str],
    root: Path,
    scripts: Path,
    config_path: Path,
    step: dict,
    config: dict,
    authoring: bool,
) -> list[str]:
    simple = simple_expansions(root, scripts, config_path)
    authoring_args = list(step.get("authoring_args", [])) if authoring else []
    exclude_args: list[str] = []
    for name in exclusions(config, step):
        exclude_args.extend(["--exclude", name])
    expanded: list[str] = []
    for token in raw_command:
        if token == "{authoring_args}":
            expanded.extend(authoring_args)
            continue
        if token == "{exclude_args}":
            expanded.extend(exclude_args)
            continue
        value = token
        for placeholder, replacement in simple.items():
            value = value.replace(placeholder, replacement)
        expanded.append(value)
    return expanded


def expand_value(value: str, root: Path, scripts: Path, config_path: Path) -> str:
    result = value
    for placeholder, replacement in simple_expansions(root, scripts, config_path).items():
        result = result.replace(placeholder, replacement)
    return result


def resolve_cwd(step: dict, root: Path, scripts: Path, config_path: Path) -> Path:
    raw = step.get("cwd", "root")
    if raw == "root":
        return root
    if raw == "script":
        return scripts
    if raw == "config":
        return config_path.parent
    if not isinstance(raw, str) or not raw:
        raise ConfigError(f"step {step.get('label')} cwd must be a nonempty string")
    candidate = Path(expand_value(raw, root, scripts, config_path))
    if not candidate.is_absolute():
        candidate = root / candidate
    try:
        candidate.resolve().relative_to(root)
    except ValueError as exc:
        raise ConfigError(f"step {step.get('label')} cwd escapes the skill root") from exc
    return candidate.resolve()


def display_path(path: Path, root: Path) -> str:
    try:
        return str(path.relative_to(root))
    except ValueError:
        return str(path)


def compact_output(output: str, limit: int) -> list[str]:
    lines = output.strip().splitlines()
    if len(lines) <= limit:
        return lines
    return [*lines[:limit], f"... omitted {len(lines) - limit} output line(s)"]


def output_status(output: str) -> Optional[str]:
    first = next((line.strip() for line in output.splitlines() if line.strip()), "")
    return "SKIP" if first.startswith("SKIP") else None


def run_step(
    step: dict,
    config: dict,
    root: Path,
    scripts: Path,
    config_path: Path,
    authoring: bool,
    timeout_override: Optional[float],
    detail_limit: int,
) -> tuple[str, str, list[str]]:
    label = step["label"]
    if step.get("authoring_only") and not authoring:
        return "SKIP", "authoring mode not selected", []
    for requirement in step.get("requires", []):
        required = Path(expand_value(requirement, root, scripts, config_path))
        if not required.exists():
            reason = f"missing {display_path(required, root)}"
            return ("SKIP" if step.get("optional") else "FAIL"), reason, []
    try:
        cwd = resolve_cwd(step, root, scripts, config_path)
    except ConfigError as exc:
        return "FAIL", str(exc), []
    if not cwd.is_dir():
        reason = f"working directory missing: {cwd}"
        return ("SKIP" if step.get("optional") else "FAIL"), reason, []
    command = expand_command(
        step["command"], root, scripts, config_path, step, config, authoring
    )
    timeout = timeout_for(config, step, timeout_override)
    started = time.monotonic()
    try:
        result = subprocess.run(
            command,
            cwd=cwd,
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
        )
    except FileNotFoundError:
        reason = f"executable not found: {command[0]}"
        return ("SKIP" if step.get("optional") else "FAIL"), reason, []
    except subprocess.TimeoutExpired as exc:
        output = ""
        if exc.stdout:
            output += exc.stdout if isinstance(exc.stdout, str) else exc.stdout.decode("utf-8", "replace")
        if exc.stderr:
            output += exc.stderr if isinstance(exc.stderr, str) else exc.stderr.decode("utf-8", "replace")
        return "FAIL", f"timed out after {timeout:g}s", compact_output(output, detail_limit)
    elapsed = time.monotonic() - started
    output = (result.stdout or "") + (result.stderr or "")
    details = compact_output(output, detail_limit)
    if result.returncode == 0:
        skip_enabled = step.get("skip_output", config.get("skip_output", False))
        status = (output_status(output) if skip_enabled else None) or "PASS"
        return status, f"{elapsed:.1f}s", details if status == "SKIP" else []
    return "FAIL", f"exit {result.returncode}, {elapsed:.1f}s", details


def main(argv: Optional[list[str]] = None) -> int:
    default_root = Path(__file__).resolve().parent.parent
    parser = argparse.ArgumentParser(
        description="Run the configured check-only validation suite."
    )
    parser.add_argument(
        "path", nargs="?", default=str(default_root),
        help="skill directory (default: the parent of scripts/)",
    )
    parser.add_argument(
        "--config", type=Path, default=None,
        help="suite JSON file (default: scripts/check-all.json beside this script)",
    )
    parser.add_argument(
        "--authoring", action="store_true",
        help="include authoring-only steps and expand step authoring_args",
    )
    parser.add_argument(
        "--timeout", type=positive_float, default=None, metavar="SECONDS",
        help="override every step timeout",
    )
    parser.add_argument(
        "--max-output-lines", type=positive_int, default=None, metavar="N",
        help="maximum failure detail lines per step (default: configuration or 5)",
    )
    parser.add_argument(
        "--list", action="store_true",
        help="list configured step labels without running them",
    )
    args = parser.parse_args(argv)

    root = Path(args.path).resolve()
    scripts = Path(__file__).resolve().parent
    config_path = (args.config or scripts / "check-all.json").resolve()
    try:
        config = load_config(config_path)
        detail_limit = output_limit(config, args.max_output_lines)
        if not root.is_dir():
            raise ConfigError(f"skill directory does not exist: {root}")
        # Validate timeouts before running anything.
        for step in config["steps"]:
            timeout_for(config, step, args.timeout)
    except ConfigError as exc:
        print(f"ERROR {exc}")
        return 2

    if args.list:
        for step in config["steps"]:
            suffix = " (authoring only)" if step.get("authoring_only") else ""
            print(f"{step['label']}{suffix}")
        return 0

    counts = {"PASS": 0, "SKIP": 0, "FAIL": 0}
    for step in config["steps"]:
        status, reason, details = run_step(
            step, config, root, scripts, config_path, args.authoring,
            args.timeout, detail_limit,
        )
        counts[status] += 1
        print(f"{status} {step['label']}: {reason}")
        for line in details:
            print(f"  {line}")
    total = len(config["steps"])
    print(
        f"Suite {'failed' if counts['FAIL'] else 'passed'}: "
        f"{counts['PASS']} passed, {counts['SKIP']} skipped, "
        f"{counts['FAIL']} failed of {total} step(s)"
    )
    return 1 if counts["FAIL"] else 0


if __name__ == "__main__":
    for _stream in (sys.stdout, sys.stderr):
        if hasattr(_stream, "reconfigure"):
            _stream.reconfigure(errors="backslashreplace")
    raise SystemExit(main())
