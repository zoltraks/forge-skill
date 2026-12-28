# Scripts

## Purpose

> **Scope:** Contracts and safety classes of the tools under `scripts/`

> **Key items:** tool table, safety classes, exit statuses, invocation convention

Run every tool in place - `python3 <skill-root>/scripts/<tool>.py`.
The tools are self-contained single files, standard library only.

## Tools

| Tool                  | Class        | What it does                                                                                                             |
|-----------------------|--------------|--------------------------------------------------------------------------------------------------------------------------|
| `check-update.py`     | read-only*   | Explicit upstream check, `STATUS` + key=value                                                                            |
| `check-all.py`        | read-only    | Runs the local validation suite with compact PASS/FAIL output                                                            |
| `check-all.json`      | read-only    | Validation-suite step, timeout, and orchestration configuration                                                          |
| `tooling.json`        | read-only    | Member-specific validator and scan policy                                                                                |
| `validate-skill.py`   | read-only    | Validates Forge or a generated tree per `--profile`, never runs targets                                                  |
| `render-templates.py` | staged-write | Renders templates to staging, writes target on `--write`                                                                 |
| `run-evals.py`        | staged-write | Enumerates eval cases, scaffolds the manual paired harness, and tracks arm status                                        |
| `convert-source.py`   | converter    | Converts a local source via an approved MarkItDown                                                                       |
| `audit-skill.py`      | read-only    | Inventories skills and collections, `--discover` scans platform roots, `--load-profile` reports per-surface load metrics |
| `archive-skill.py`    | staged-write | Snapshots, lists, and restores archives, dry-run until `--apply`                                                         |
| `compact-evals.py`    | read-only    | Reports evals.json compaction candidates - duplicate prompts, repeated checks, savings estimates                         |
| `optimize-docs.py`    | staged-write | Stages, validates, applies, and verifies agent-written document candidates, dry-run until `apply --write`                |
| `trace-intake.py`     | read-only*   | Traces agent intake paths per host and operation, prices them, renders text, JSON, Markdown, or HTML                     |
| `check-contents.py`   | read-only*   | Verifies numeric `## Contents` line anchors, notes name-only maps, `--fix` re-anchors eligible tables                    |
| `check-references.py` | read-only    | Verifies relative file references in rule documents resolve                                                              |
| `check-skeleton.py`   | read-only    | Verifies shared process files carry their required sections                                                              |
| `check-canonical.py`  | read-only    | Reports missing load-bearing contract markers in member copies of the canonical shared procedures                        |
| `sync-shared.py`      | read-only*   | Reports drift of one or more named shared files across member checkouts, `--sync` writes canonical copies                |
| `trigger-rate.py`     | read-only    | Aggregates recorded trigger-run JSONL logs into split rates and the best validation iteration                            |

The `check-update.py` footnote: it runs `git fetch`, which writes remote-tracking refs under `.git` but never touches the working tree.

The `check-contents.py` footnote: `--fix` rewrites Line cells in place - opt-in only, and `format-table.py` restores column alignment afterwards.

The `sync-shared.py` footnote: multiple relpaths run as one batch, and without `--canonical` the tool elects the copy differing from fewest others, breaking ties alphabetically - the election is printed on the `canonical=` line.

The `trigger-rate.py` footnote: it aggregates JSON Lines records produced by an external harness and never executes the target skill, an agent, or a model.

The `run-evals.py` footnote: it is a manual-harness scaffold that never calls a model API, launches an agent, executes the skill, or grades output.
It writes only at the operator-passed `--output` directory inside the skill's local workspace, preserves existing records, and `--mark` updates only arm status and notes.

A table that declares no line column is a name-only map - it reports one NOTE and skips both verification and `--fix`, per the name-only-map convention.

The `validate-skill.py` tool takes `--profile astra|spec` - `astra` (the default) enforces the full member contract, `spec` enforces only the portable specification surface: `SKILL.md`, frontmatter rules, resolvable references, no unresolved placeholders, and the canonical evals schema when `evals.json` exists.

Its adversarial frontmatter audit rejects instruction-like description text, hidden zero-width, Unicode-tag, or bidirectional-control characters, ASCII homoglyph risks, and over-limit `description` or `compatibility` values in both profiles.

A `spec` run on a tree carrying the astra member markers (`AGENTS.md`, `scripts/check-update.py`, `process/skill-activation.md`) closes with a profile-mismatch advisory as its last line.

Eval issues name the list position and add the eval `id` when the two differ.

## Safety Classes

- **read-only** - inspects and reports, no filesystem writes outside `.git` remote-tracking refs, no network beyond the documented `git fetch`.
- **staged-write** - writes only inside a staging or gitignored `work/` directory it created or was given, a user-facing target outside that boundary is written only on explicit `--write` after safety checks.
- **converter** - invokes an external binary via subprocess with a preflighted absolute path, never installs, clones, or fetches on its own.

## Exit Statuses

| Tool                  | 0                        | 1                              | 2                     |
|-----------------------|--------------------------|--------------------------------|-----------------------|
| `check-update.py`     | always                   | -                              | -                     |
| `validate-skill.py`   | pass                     | issues found                   | -                     |
| `render-templates.py` | staged/written           | validation failure             | -                     |
| `run-evals.py`        | listed/scaffolded/marked | harness input or write failure | usage error           |
| `convert-source.py`   | converted                | preflight/invoke fail          | converter unavailable |
| `audit-skill.py`      | inspected                | nothing inspectable            | usage error           |
| `archive-skill.py`    | done/dry-run             | failure                        | usage error           |
| `compact-evals.py`    | inspected                | nothing inspectable            | usage error           |
| `optimize-docs.py`    | completed                | findings or failures           | usage error           |
| `trace-intake.py`     | traced                   | no instruction surface         | usage error           |
| `check-contents.py`   | pass                     | issues found                   | -                     |
| `check-references.py` | pass                     | issues found                   | -                     |
| `check-skeleton.py`   | inspected                | nothing inspectable            | usage error           |
| `check-canonical.py`  | inspected                | nothing inspectable            | usage error           |
| `sync-shared.py`      | inspected/done           | refused                        | usage error           |
| `trigger-rate.py`     | aggregated               | no matching records            | usage error           |

## Boundaries

- No tool commits, pushes, deletes, or overwrites existing files without an explicit flag.
- The `validate-skill.py` tool reads target scripts but never executes them.
- The `run-evals.py` tool never calls a model API or executes the skill, and its `--output` path is required at run time and must resolve to a subdirectory of the owning skill outside `evals/`.
- The `audit-skill.py` tool is read-only end to end - `--discover` scans the platform roots table in the `references/platform-paths.md` registry and writes nothing.
  The `--load-profile` flag adds per-surface metrics for explicit targets:
  the `description_chars`, `skill_md_bytes` / `skill_md_lines` entries, a `section` line per real `## ` heading outside fenced blocks, the `dir_bytes` totals, `indexes` naming directories with a `README.md` index, and `section_map` lines reporting each long Markdown file's Contents-or-load-note state, mechanical exemption, and largest heading-delimited block.
- Every audit scans UTF-8-decodable package files for zero-width characters, Unicode tag-range characters, and bidirectional controls, reporting `hidden_unicode` findings with file, line, and character class while skipping undecodable binary files.
- The `archive-skill.py` tool never deletes - restores preserve conflicting files under a `<name>.conflict-<timestamp>` suffix instead of overwriting them.
- The `compact-evals.py` tool is read-only end to end - it parses `evals/evals.json` under a skill directory or a direct JSON path and reports findings, it never rewrites the suite.
- The `convert-source.py` tool treats document content as untrusted data - the only subprocess argument is the resolved file path.
- The `optimize-docs.py` tool's `propose` command writes `proposal.md` and `proposal.json` into the stage - detected opportunities per document with line, technique, and an estimated phrase saving - and edits nothing.
- The `optimize-docs.py` tool writes only its stage until `apply --write` or `restore --write` - it refuses a source changed since planning, restores the original encoding, line endings, and permissions, replaces files atomically, and calls no model or network service, only an explicitly configured local `--token-counter` command.
- The `sync-shared.py` tool writes member copies only on the explicit `--sync` flag - an absent or unlisted `--canonical` member is a hard refusal and the tool never creates the canonical copy.
- The `trigger-rate.py` tool is read-only end to end - it parses the labeled query suite and recorded run logs, warns on rows outside the suite, and writes nothing.

## Document-Formatting Tools

The document-formatting battery lives in this directory and loads only for document-formatting tasks: `detect-encoding.py`, `census-document.py`, `normalize-chars.py`, `split-sentences.py`, `reflow-prose.py`, `wrap-prose.py`, `format-table.py`, `align-comments.py`, `validate-document.py`, `check-document.py`, `diff-content.py`, `renumber-sections.py`.

The `reflow-prose.py` tool refuses `--wrap` or `--justify` on a document that reads as unwrapped - over-width lines that open their own prose units rather than continuing wrapped text.
Pass `--convert` for an intentional layout conversion.
The `--loose` flag reflows only multi-line blocks that contain an over-width line and leaves unwrapped sentences alone.

Both `reflow-prose.py` and `format-table.py` accept a directory as well as a file and skip `work/`, the `.git/` tree, and every `--exclude NAME` component - produced documents under `assets/`, `examples/`, and `templates/` keep their own conventions and stay excluded from format sweeps.
