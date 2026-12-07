#!/usr/bin/env python3
"""Aggregate recorded trigger-eval run logs into trigger rates.

Usage:
  python3 scripts/trigger-rate.py --queries evals/trigger-queries.json --logs runs.jsonl
  python3 scripts/trigger-rate.py --queries evals/trigger-queries.json --logs runs.jsonl --format json

The log is JSON Lines. Each record carries iteration, split, polarity, query, and
triggered, for example:
  {"iteration": 1, "split": "train", "polarity": "positive", "query": "...", "triggered": true}

The tool only aggregates logs recorded by an external harness. It never runs an agent,
model, or target skill, and it writes nothing. Exit 0 means records aggregated, 1 means
input or coverage failure, and 2 means a usage error.
"""

from __future__ import annotations

import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path

REQUIRED = {"iteration", "split", "polarity", "query", "triggered"}


def load_queries(path: Path) -> dict[str, set[str]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"query file is invalid: {exc}") from exc
    try:
        positive = {str(q) for q in data["positive"] if str(q).strip()}
        negative = {str(q) for q in data["negative"] if str(q).strip()}
    except (KeyError, TypeError) as exc:
        raise ValueError("query file needs positive and negative arrays") from exc
    if len(positive) < 8 or len(negative) < 8:
        raise ValueError("query file needs at least eight positive and eight negative queries")
    return {"positive": positive, "negative": negative}


def load_logs(path: Path) -> list[dict]:
    rows: list[dict] = []
    try:
        lines = path.read_text(encoding="utf-8").splitlines()
    except OSError as exc:
        raise ValueError(f"cannot read log file: {exc}") from exc
    for number, line in enumerate(lines, 1):
        if not line.strip():
            continue
        try:
            row = json.loads(line)
        except json.JSONDecodeError as exc:
            raise ValueError(f"log line {number} is not JSON") from exc
        missing = REQUIRED - row.keys()
        if missing:
            raise ValueError(f"log line {number} misses {', '.join(sorted(missing))}")
        rows.append(row)
    if not rows:
        raise ValueError("log file carries no records")
    return rows


def rate(hits: int, total: int) -> float:
    return hits / total if total else 0.0


def aggregate(queries: dict[str, set[str]], rows: list[dict]) -> dict:
    known = queries["positive"] | queries["negative"]
    usable: list[dict] = []
    warnings: list[str] = []
    for index, row in enumerate(rows, 1):
        split = str(row["split"]).lower()
        polarity = str(row["polarity"]).lower()
        query = str(row["query"])
        if split not in {"train", "validation"} or polarity not in {"positive", "negative"}:
            warnings.append(f"line {index}: unrecognized split or polarity")
            continue
        if query not in known or query not in queries[polarity]:
            warnings.append(f"line {index}: query is outside the labeled suite")
            continue
        try:
            iteration = int(row["iteration"])
        except (TypeError, ValueError):
            warnings.append(f"line {index}: iteration is not an integer")
            continue
        usable.append({"iteration": iteration, "split": split, "polarity": polarity,
                       "query": query, "triggered": bool(row["triggered"])})
    if not usable:
        raise ValueError("no log records match the query suite")
    cells: dict[tuple, dict[str, int]] = defaultdict(lambda: {"hits": 0, "total": 0})
    for row in usable:
        key = (row["iteration"], row["split"], row["polarity"])
        cells[key]["total"] += 1
        cells[key]["hits"] += int(row["triggered"])
    iterations: dict[int, dict] = {}
    for iteration in sorted({key[0] for key in cells}):
        entry: dict[str, dict] = {}
        for split in ("train", "validation"):
            entry[split] = {}
            for polarity in ("positive", "negative"):
                cell = cells.get((iteration, split, polarity), {"hits": 0, "total": 0})
                entry[split][polarity] = {**cell, "rate": rate(cell["hits"], cell["total"])}
        validation = entry["validation"]
        entry["validation_score"] = (validation["positive"]["rate"] -
                                     validation["negative"]["rate"])
        iterations[iteration] = entry
    best = min(iterations, key=lambda n: (-iterations[n]["validation_score"], n))
    return {"iterations": [{"iteration": n, **iterations[n]} for n in sorted(iterations)],
            "best_iteration": best, "warnings": warnings,
            "records": len(usable), "ignored_records": len(rows) - len(usable)}


def text_report(model: dict) -> str:
    lines = [f"TRIGGER-RATE records={model['records']} ignored={model['ignored_records']}"]
    for row in model["iterations"]:
        lines.append(
            "iteration={iteration} train_positive={tp:.2f} train_negative={tn:.2f} "
            "validation_positive={vp:.2f} validation_negative={vn:.2f} validation_score={score:.2f}".format(
                iteration=row["iteration"],
                tp=row["train"]["positive"]["rate"], tn=row["train"]["negative"]["rate"],
                vp=row["validation"]["positive"]["rate"], vn=row["validation"]["negative"]["rate"],
                score=row["validation_score"]))
    lines.append(f"best_iteration={model['best_iteration']}")
    lines.extend(f"warning={warning}" for warning in model["warnings"])
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--queries", type=Path, required=True)
    parser.add_argument("--logs", type=Path, required=True)
    parser.add_argument("--format", choices=("text", "json"), default="text")
    args = parser.parse_args(argv)
    try:
        model = aggregate(load_queries(args.queries), load_logs(args.logs))
    except ValueError as exc:
        print(f"ERROR {exc}", file=sys.stderr)
        return 1
    print(json.dumps(model, indent=2) if args.format == "json" else text_report(model), end="")
    return 0


if __name__ == "__main__":
    sys.exit(main())
