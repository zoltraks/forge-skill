# Document Optimization

## Purpose

> **Scope:** The prose-optimization procedure for the Markdown documents of a named skill or collection - agent-written candidates, deterministic validation, atomic application, and a measured report

> **Key items:** scope and classification, semantic rules, formatting contract, staged pipeline, validation gate, report

This file defines how the agent rewrites skill documents for information density, clarity, and context efficiency without changing operational behavior.

Skill documents are executable specifications in natural language - optimize content, never formatting.

The tool `scripts/optimize-docs.py` owns the deterministic half - discovery, classification, measurement, staging, validation, application, and verification.

The agent owns the semantic half - each candidate rewrite and its requirement trace.

No script establishes semantic equivalence of natural-language instructions on its own, and regular-expression compression never substitutes for semantic editing.

## Contents

| Section                  | Line |
|--------------------------|------|
| When This Applies        | 37   |
| Inputs                   | 51   |
| Scope And Classification | 58   |
| Semantic Rules           | 79   |
| Structural Rules         | 107  |
| Ambiguity And Conflicts  | 121  |
| Formatting Contract      | 131  |
| Procedure                | 145  |
| Measurements             | 248  |
| Report                   | 258  |
| What Does Not Apply      | 270  |

Read only the sections relevant to the task.

## When This Applies

The request asks to optimize, tighten, condense, or clarify the prose of a named skill's or collection's documents, or to run the document optimizer on a named directory.

A request to restructure for lazy loading, slim the router, or compact evals follows `process/skill-optimization.md` instead, and a repair request follows `process/skill-healing.md`.

A target that is this repository runs under `process/skill-maintenance.md`, which adds the registration, version, and validation rules, and always stops at the proposal gate below before any candidate is written.

A collection target optimizes root files only - members are nested repositories that the tool excludes by default, and each member is optimized in its own repository under its own rules.

An instruction to execute the optimization on a named directory authorizes in-place application of candidates that pass every gate below.

Without a named target, ask for it before any file changes - routine implementation choices that the repository's conventions resolve need no question.

## Inputs

- The target directory, plus optional `--include` and `--exclude` globs.
- The target's governing documents - `AGENTS.md`, `STYLE.md`, and maintenance rules - which the tool lists in each brief and which outrank this file on formatting.
- An optional local tokenizer command (`--token-counter`) and its name and version (`--token-counter-name`).
- An optional report path and processing budget.

## Scope And Classification

The tool inventories every Markdown file under the target in sorted order and classifies it before any technique applies.

| Class                                                                         | Default status | Reason                                    |
|-------------------------------------------------------------------------------|----------------|-------------------------------------------|
| `skill-router`, `skill-entry`, `agent-instructions`, `procedure`, `reference` | candidate      | Instruction surfaces                      |
| `governance`, `resource-index`, `language-rules`, `document`, `other`         | candidate      | Instruction-bearing support documents     |
| `license`, `history`, `fixture`, `template`, `example`, `generated`, `report` | protected      | Records, fixtures, and produced artifacts |
| `human-overview`, `governance-human`                                          | protected      | Human-facing material                     |
| `translation`                                                                 | protected      | Bilingual pair data, language-bound text  |
| gitignored, symlinked, non-UTF-8, nested-repository, or filter-excluded paths | excluded       | Outside the authorized or decodable scope |

Decision records under `decisions/` or `adr/` classify as `history`, and files under a `template/` or `templates/` directory classify as `template`.

The `--unprotect CLASS` option admits a protected class only on explicit user authorization.

Never traverse symbolic links, dependencies, caches, Git internals, ignored work directories, or unrelated projects.

Never delete, rename, move, or split a file, and never add or relocate a skill resource - report such ideas as structural opportunities in the trace instead.

## Semantic Rules

Remove what does not change execution or interpretation - decorative introductions, redundant role declarations, repeated conclusions, generic explanations, and filler transitions.

Prefer grammatical, concise English in active voice and imperative mood, and replace verbose phrasing with a simpler equivalent.

Turn repeated sentence patterns into a rule, list, or decision table only when clarity improves.

Keep rationale that explains a non-obvious decision or prevents a wrong execution.

Never drop articles, conjunctions, or auxiliaries mechanically, and never introduce telegraphic style, invented abbreviations, symbolic notation, or custom syntax to save tokens.

Keep the document's language and terminology, and change an operational term only to one the repository already defines as equivalent.

Keep every requirement, prohibition, permission, default, condition, exception, dependency, order, termination condition, and verification step.

Keep the distinction between mandatory, recommended, optional, and prohibited behavior, along with quantifiers, negation, scope, conditionals, and temporal relations.

Never shift the meaning of `only`, `unless`, `except`, `all`, `each`, `any`, `before`, `after`, `until`, `and`, `or`, `must`, `should`, `may`, or `never`.

Keep identifiers, commands, arguments, paths, URLs, field names, enumerations, literals, schema constraints, error messages, activation phrases, and contractually fixed wording exactly.

Keep versions, authorship, licensing, citations, and compatibility metadata unless the user authorizes a change.

Shorten a skill description only when every activation condition and trigger term survives.

Never replace a precise instruction with a shorter, less restrictive one.

## Structural Rules

Prefer explicit instructions over narrative about what the agent is expected to do.

Express mutually exclusive paths as a decision table or scoped conditional rules where that helps, and state precedence when several conditions can apply.

Keep phase boundaries, workflow dependencies, and approval gates.

Merge duplicated rules only when the authority, scope, and load availability of each copy survive - keep deliberate repetition in a selectively loaded procedure.

Never make a procedure depend on a file the agent is not instructed to load.

Keep the root skill document to routing, global invariants, prerequisites, and resource selection.

## Ambiguity And Conflicts

Detect conflicting, incomplete, obsolete, duplicated, or ambiguous rules before rewriting them, and compare each with its authoritative procedure and dependent documents.

When the repository establishes the resolution, keep it and cite the source in the trace.

When it does not, keep the affected passage unchanged, record the conflict in the trace, and continue with independent safe edits - the document then closes as `partial`.

Never choose silently between incompatible rules, and never use compression to hide a contradiction or drop an unresolved exception.

## Formatting Contract

The target's `STYLE.md` governs formatting and outranks every optimization preference - without one, infer the conventions from the existing files and keep them.

Never optimize whitespace for byte or token count.

- Keep one logical source line per paragraph, list item, or blockquote where the document uses that layout, and never hard-wrap prose or join unrelated sentences.
- Keep the sentence and paragraph separation convention, heading hierarchy and capitalization, list markers, indentation, fences, and intentional line breaks.
- Keep tables aligned by source width with the declared column count, escaped pipes, code-span pipes, alignment markers, and intentionally empty cells - recalculate widths with the repository's table formatter after editing a cell.
- Keep `## Contents` columns and update line anchors when sections move.
- Keep diagram geometry, aligned comments, code indentation, encoding, BOM, line endings, final newline, and file permissions.

When style rules conflict or the encoding is undetermined, leave the formatting unchanged and report it.

## Procedure

Sample the host clock first and keep the start for the closing timing line.

### 1. Discovery And Baseline

Run `python3 <skill-root>/scripts/optimize-docs.py scan <target>` and read the target's governing documents.

Record the instruction source governing the run - this procedure alone, a directly loaded external specification, or both - and carry it into the report and final answer.

When the target is a Git worktree, record `git status --short` as baseline and disclose pre-existing dirty or staged files in the report.

Run the target's own validators and record their failures as baseline state, never as defects of this run.

Run `python3 <skill-root>/scripts/optimize-docs.py plan <target>` - it stages byte copies, hashes, encodings, per-document briefs, and `queue.md` in an empty stage under this skill's gitignored `work/` tree, or under `--stage`.

The stage and the report directory are excluded from discovery, so run artifacts never become targets.

### 2. Proposal Gate

Run `python3 <skill-root>/scripts/optimize-docs.py propose <stage>` - it writes `proposal.md` and `proposal.json` with each queued document's detected opportunities, their line, the technique that would resolve each, sentences repeated across files, and an estimated phrase saving.

Detection is a heuristic guide, never an edit - verbose phrases, filler words, role declarations, long sentences, repeated openings, and duplicated sentences each still pass the semantic and structural rules, and a duplicate stays when each copy is needed where it loads.

When the request asks what would change, or the target is this repository, present the proposal as the answer, then wait for approval of the document set before writing any candidate.

That answer states, per document, what changes and how, which documents stay unchanged and why, and which findings are kept on purpose.

An approved subset narrows the queue, and the remaining documents close as `unchanged` with the reason `not approved`.

### 3. Planning

Work `queue.md` in order - routers and frequently loaded procedures first, rarely loaded references last - so no discovered document is silently skipped.

For each document, read its brief, the original, and only the related and governing documents the brief names, never the whole repository.

Record the role, opportunities, protected requirements, dependencies, and expected benefit before writing.

### 4. Candidate Generation

Write the full candidate to `candidate/<rel>` and its trace to `trace/<rel>.json` in the format the brief shows - the trace's `changes` entries quote each original clause, its replacement, and why the meaning holds.

Process a large document section by section, keep cross-section relationships, and prefer targeted edits over wholesale rewrites.

Record a document that cannot improve without losing clarity or precision with `optimize-docs.py mark <stage> <rel> --status unchanged --reason "<why>"`, or `--status blocked` with `--conflict` entries.

Never edit a candidate to meet a size target - a concise document stays unchanged, and no per-file reduction quota exists.

### 5. Validation

Run `python3 <skill-root>/scripts/optimize-docs.py check <stage>` until it reports `STATUS OK`.

The check rejects a candidate that does any of the following:

- Changes frontmatter, a fence, or an HTML comment.
- Loses a code span, link, URL, quoted literal, number, or heading.
- Changes heading order, table shape, or alignment.
- Adds hard wraps or trailing whitespace.
- Breaks a new link.
- Drifts a Contents anchor.
- Fails the table formatter where the original passed.
- Lacks a trace.

The `--allow-protected <rel>` option on `plan` downgrades protected-span changes in one document to warnings, on explicit authorization only.

Review every warning against the trace - a `normative-drop` warning means a modal or negation count fell, and each fall must map to a traced consolidation, never a lost rule.

Re-read each candidate against its original and confirm that every normative clause survives with the same authority, scope, conditions, and exceptions.

Syntactic validation, token reduction, and self-review are not proof of behavioral equivalence.

Run the target's validators, document tests, and regression evals on the candidates where they exist, and compare original and optimized instructions under identical inputs, settings, and criteria, including negative and boundary cases, when model evaluation is available.

Add a targeted regression test when the existing suite does not cover changed operational behavior.

When behavioral verification is unavailable, say so and mark uncertain candidates `unchanged` rather than applying them.

### 6. Application

Run `optimize-docs.py apply <stage>` for the dry-run listing, then `apply <stage> --write`.

Apply re-validates every candidate, refuses a source whose hash changed since planning, restores the original BOM, line endings, final newline, and permissions, and replaces each file atomically.

Rejected, pending, blocked, and unchanged documents are never written, and unrelated or uncommitted work is never reverted.

Before writing a target path already modified, staged, added, or untracked in the baseline Git status, confirm that the user's authorization covers that open change set. Otherwise leave the document unchanged and record the boundary.

Use the dry run alone when the user asked for it or application is not authorized.

When the target versions documents through their own `<!-- Version: x.y.z | Date: ... -->` comment, add `--bump-version-comments` - apply bumps each written document's comment once and sets its date, while candidates leave the comment untouched so the check stays strict.

### 7. Final Verification

Run `optimize-docs.py verify <stage>` - it rescans the target, assigns every discovered document a final status, recomputes metrics from the actual files, re-runs the table check for idempotence, and writes the report.

Re-run the target's validators and review the final diff for unrelated changes, lost content, formatting drift, and broken references.

When a post-application check fails because a utility edit is wrong, run `optimize-docs.py restore <stage> --only <rel> --write` for the affected files and report the failure.

When validation exposes a correction that should remain, fold it into the candidate and trace, restore the affected applied file while its apply hash still matches, and reapply through `apply --write` - never hand-edit an applied file outside the utility.

Delete only the stage the run created, and only when the user does not need its evidence.

## Measurements

The tool reports bytes, characters, lines, logical lines, and words per document and in aggregate.

Token counts come only from a configured tokenizer, named with its version - otherwise tokens report as not measured, and the `chars/4` figure stays labeled as an estimate.

Static size is not runtime context consumption - report tokens loaded, tool calls, latency, and cost per successful task only from execution traces that record them.

Never claim that a smaller file runs faster or cheaper without that evidence.

## Report

The `verify` command writes the report skeleton with these sections - Executive Summary, Target And Scope, Utility Implementation And Usage, Optimization Method, Baseline And Final Measurements, Per-Document Results, Validation And Behavioral Evidence, Unresolved Conflicts And Rejected Changes, Structural Optimization Opportunities, and Final Assessment.

The agent replaces each `TBD` with the behavioral evidence and the final assessment, keeps measured, estimated, and prospective figures distinct, and claims no cross-agent improvement without an evaluation that shows it.

Target And Scope or the final answer names the instruction source and any pre-existing dirty-target state recorded at baseline.

Final statuses are `optimized`, `partial`, `unchanged`, `protected`, `excluded`, `rejected`, `blocked`, and `pending` - every document not optimized names its reason.

The report stays outside the optimized documents unless the user asks otherwise.

## What Does Not Apply

- No commit, push, publication, or installation - each needs its own request.
- No external model call - the host agent is the semantic engine, and document content leaves the machine only through a tokenizer command the user configured.
- No structural change - new resources, relocations, splits, and moves stay proposals.
- No mutation of a member checkout on collection authority.

The guiding rule: write the shortest clear instruction that keeps every operationally significant detail, and when conciseness competes with precision or the established formatting, choose precision and the formatting.
