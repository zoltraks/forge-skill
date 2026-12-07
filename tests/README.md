# Tests

## Purpose

> **Scope:** Index of the deterministic unit tests under `tests/`

> **Key items:** suite table, invocation

Every tool under `scripts/` carries a test file here, covering at least one failing fixture.
Synthetic skill trees are built in temporary directories - no shipped fixtures are required.

## Suite

| File                       | Tool covered                  |
|----------------------------|-------------------------------|
| `test_audit_skill.py`      | `scripts/audit-skill.py`      |
| `test_archive_skill.py`    | `scripts/archive-skill.py`    |
| `test_compact_evals.py`    | `scripts/compact-evals.py`    |
| `test_optimize_docs.py`    | `scripts/optimize-docs.py`    |
| `test_trace_intake.py`     | `scripts/trace-intake.py`     |
| `test_format_table.py`     | `scripts/format-table.py`     |
| `test_convert_source.py`   | `scripts/convert-source.py`   |
| `test_render_templates.py` | `scripts/render-templates.py` |
| `test_validate_skill.py`   | `scripts/validate-skill.py`   |
| `test_trigger_rate.py`     | `scripts/trigger-rate.py`     |

## Invocation

```
python3 -m unittest discover -s tests -v
```

Part of the maintenance validation suite in `docs/MAINTENANCE.md`.
