# Skill Maintenance

## Purpose

> **Scope:** Rules for extending, restructuring, and maintaining the forge-skill repository itself

> **Key items:** directory roles, file naming, registration contract, addition procedures, validation

These rules apply to the skill's own files.
Document-production rules live in `process/` and `references/`, prose style lives in `docs/STYLE.md`, the intake procedure is `process/skill-maintenance.md`.

## Change Coverage

Before applying a requested change, adjustment, improvement, or extension, check whether the need is already covered - fully or partially - by an existing rule, procedure, template, script, or registry entry elsewhere in the repository.

Extend or adjust the existing coverage rather than adding a parallel rule, and when more than one placement could hold the change, choose the one that keeps the corpus deduplicated and cheapest for the consuming agent to load.

## Directory Roles

| Directory     | Role                                                      |
|---------------|-----------------------------------------------------------|
| `process/`    | Pipeline, lifecycle, conversion, research, contract files |
| `references/` | Specifications, conventions, and methodology evidence     |
| `templates/`  | Generation skeletons and the output-path map              |
| `scripts/`    | Mechanical tools: validation, rendering, conversion       |
| `docs/`       | Repository-governance documents for the skill itself      |
| `evals/`      | Behavioral regression prompts                             |
| `platform/`   | Verified host-placement notes                             |
| `tests/`      | Deterministic unit tests and synthetic fixtures           |

Root files govern the repository: `SKILL.md`, `AGENTS.md`, `README.md`, `CHANGELOG.md`, `LICENSE.md`, `.gitignore`.

`work/` is gitignored run scratch - run state, converted text, staged output.
Its content never promotes into tracked files without provenance review.

Keep rule files one level deep under their directory.
Do not nest subdirectories inside `process/`, `references/`, `templates/`, or `tests/` beyond the recorded `tests/fixtures/` container.
A directory that must hold subdirectories keeps only directories at that level - `README.md` is the standard exception - and files and child directories do not mix without a recorded reason.

## File Naming

Authored filenames are lowercase kebab-case.
Conventional uppercase names stay exempt - `README.md`, `AGENTS.md`, `LICENSE.md`, and the governance documents under `docs/` - `STYLE.md`, `VERSIONING.md`, `MAINTENANCE.md`, `SECURITY.md`, `CONTRIBUTING.md`.

Procedure and rule documents carry at least two words in `<domain>-<role>` or `<verb>-<object>` form, keeping three or more words where meaningful - `process/` and `references/` follow it:
`skill-development.md`, `project-housekeeping.md`, `source-conversion.md`.
A file named for a single unambiguous thing may keep one word - `templates/map.json`, a fixture, or an operation name.
Document exceptions for recognized identifiers.

- Tools under `scripts/`: `<verb>-<object>.py` - `validate-skill.py`, `render-templates.py`.
- Templates under `templates/`: two words plus `.template` suffix - `skill-router.template`, `collection-router.template`, `skill-maintenance.template`.

Every new rule file carries an H1, a `## Purpose` section, and content sections.
Files over 300 lines add a `## Contents` table.

## Registration Contract

- Register every new or renamed resource in its directory's `README.md` index, with a line saying what it covers and when to load it.
  A procedure the router dispatches also gains a row in the `SKILL.md` Operations table - the route table is the router's share of registration, per-file catalogs stay in the indexes.
- Mirror every layout change in the `README.md` directory tree.
- `## Contents` tables carry section names only, no line numbers.
- Keep `evals/evals.json` in sync when behavior changes - ids stay unique, and removed ids are never reused, so gaps in the numeric sequence are expected, and scripted rewrites keep literal non-ASCII, the trailing newline, and the file's line-ending convention - a rewrite that splits CRLF pairs reclassifies the whole file.
- A template change keeps `templates/README.md` and the renderer's map in sync.

## External Examples

Never embed real project names, paths, or identifiers supplied with a request.
Create anonymized skill-owned examples instead - external material may be unreachable later and real names do not belong in the rule corpus.

## Adding A Procedure

1. Create `process/<two-words>.md` in the house structure.
2. Register it in `process/README.md` with its load trigger.
3. Route to it from the `SKILL.md` Operations table when it serves a request class.
4. Update the `README.md` tree when the layout changes.

## Adding A Reference

1. Create `references/<two-words>.md`.
2. Register it in `references/README.md` with its load trigger.
3. Update the `README.md` tree.
4. A contract-bearing reference - one that defines what an audit detects and how a repair shapes it - also registers a gap class and apply gate in `references/skill-hygiene.md`, a load pointer in the procedure that audits it, and a regression prompt in `evals/evals.json`.

## Adding A Template

1. Create `templates/<two-words>.template` with `{{placeholder}}` markers only.
2. Add its output-path row to `templates/README.md` and the machine map the renderer reads.
3. Cover it in `tests/` - render it, check leftover placeholders, check output path safety.
4. Update `README.md` when the layout changes.

## Adding A Tool

1. Create `scripts/<verb>-<object>.py`, standard library only, Python 3.10+.
2. Keep it a self-contained single file.
3. Under the `__main__` guard, reconfigure `sys.stdout` / `sys.stderr` with `errors="backslashreplace"`, pass explicit `encoding=` / `errors=` to every subprocess text call.
4. Document it in `scripts/README.md` with its exit statuses and safety class - read-only, staged-write, or converter.
5. Route to it from `SKILL.md` or the workflow step where it runs.
6. Cover it in `tests/`, including at least one failing fixture.

## Renaming Or Moving

Rename with `git mv` so history follows the file, then sweep every reference class:

- Path-qualified references - `process/old-name.md` links in routers, indexes, catalogs, and `evals/evals.json`.
- Bare filenames - directory `README.md` indexes cite files without their directory prefix, and a path-only sweep misses them. Guard bare patterns so the old name cannot match inside a longer name - `housekeeping.md` must not rewrite `skill-housekeeping.md`, `shot.ps1` must not rewrite `click-shot.ps1`, `serve.py` must not rewrite `observe.py`, and `development.md` must not rewrite `kotlin-development.md`.
- Tests and fixtures - assertions and fixtures encode filenames.
  A rename that updates only shipped documents breaks the suite.
- Historical documents the checkers treat as live - some validators resolve paths inside `CHANGELOG.md` and decision records, so learn which documents the repository's checks scan before assuming history is exempt.

Before `git mv`, census the destination directory for the target name and audit semantic scope - a convention-mandated name may already be claimed by a file with a different scope.
Resolve a collision by renaming the outlier to a domain-qualified name rather than overloading the shared name.

After the sweep, re-census the directory against its naming convention - the check proves compliance instead of implying it.

## Validation After Changes

Run before every proposed change set:

```bash
python3 scripts/check-all.py
```

The suite covers table formatting, the document battery, skill validation, the eval-harness smoke check, references, contents, template rendering, unit tests, the update-tool smoke check, and git whitespace.

When the change set edits tables, run an editorial table formatter on each edited file first where the host provides one - source-width table alignment is mechanical, and running it early avoids a repair cycle when the editorial battery runs.

The gate is manual by design: no CI runs these checks, so the maintainer runs the full suite before each commit.
Report every check that ran, failed, or was skipped - never claim a check that did not run.
