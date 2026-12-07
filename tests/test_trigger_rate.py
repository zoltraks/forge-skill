"""Tests for scripts/trigger-rate.py."""

from __future__ import annotations

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SCRIPT = REPO_ROOT / "scripts" / "trigger-rate.py"
QUERIES = REPO_ROOT / "evals" / "trigger-queries.json"


def run_tool(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(SCRIPT), *args], capture_output=True,
                          encoding="utf-8", errors="replace", timeout=30)


def write_log(root: Path, rows: list[dict]) -> Path:
    path = root / "runs.jsonl"
    path.write_text("\n".join(json.dumps(row) for row in rows) + "\n", encoding="utf-8")
    return path


def valid_rows() -> list[dict]:
    queries = json.loads(QUERIES.read_text(encoding="utf-8"))
    rows = []
    for iteration in (1, 2):
        for split in ("train", "validation"):
            for polarity in ("positive", "negative"):
                for index, query in enumerate(queries[polarity][:4]):
                    rows.append({"iteration": iteration, "split": split,
                                 "polarity": polarity, "query": query,
                                 "triggered": polarity == "positive" and (iteration == 2 or index < 2)})
    return rows


class TriggerRateTests(unittest.TestCase):
    def test_aggregates_and_selects_best_validation_iteration(self):
        with tempfile.TemporaryDirectory() as scratch:
            log = write_log(Path(scratch), valid_rows())
            result = run_tool("--queries", str(QUERIES), "--logs", str(log), "--format", "json")
            self.assertEqual(result.returncode, 0, result.stderr)
            data = json.loads(result.stdout)
            self.assertEqual(data["best_iteration"], 2)
            self.assertEqual(data["records"], len(valid_rows()))
            self.assertEqual(data["ignored_records"], 0)

    def test_unknown_query_warns_but_valid_rows_aggregate(self):
        with tempfile.TemporaryDirectory() as scratch:
            rows = valid_rows()
            rows.append({"iteration": 1, "split": "train", "polarity": "positive",
                         "query": "unrelated", "triggered": True})
            result = run_tool("--queries", str(QUERIES), "--logs", str(write_log(Path(scratch), rows)))
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("warning=line", result.stdout)
            self.assertIn("ignored=1", result.stdout)

    def test_no_matching_records_fails(self):
        with tempfile.TemporaryDirectory() as scratch:
            rows = [{"iteration": 1, "split": "train", "polarity": "positive",
                     "query": "unrelated", "triggered": True}]
            result = run_tool("--queries", str(QUERIES), "--logs", str(write_log(Path(scratch), rows)))
            self.assertEqual(result.returncode, 1)
            self.assertIn("no log records match", result.stderr)

    def test_malformed_log_fails(self):
        with tempfile.TemporaryDirectory() as scratch:
            log = Path(scratch) / "bad.jsonl"
            log.write_text('{"iteration": 1}\n', encoding="utf-8")
            result = run_tool("--queries", str(QUERIES), "--logs", str(log))
            self.assertEqual(result.returncode, 1)
            self.assertIn("misses", result.stderr)


if __name__ == "__main__":
    unittest.main()
