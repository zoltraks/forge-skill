# Skill Optimization

## Purpose

> **Scope:** The context-diet procedure for a named external skill - measure its load surfaces, classify findings, restructure for lazy loading, and verify the delta

> **Key items:** target resolution, mechanical measurement, dry-run plan, archive-before-mutate, byte-delta report

This file defines the optimization path of operation mode: the agent reduces a named skill's context consumption while preserving its behavior.

Follow it for requests like "optimize <skill>", "slim <skill>", "reduce
<skill>'s context cost", "make <skill> lazy-load",
or a scoped request like "compact <skill>'s evals" or "optimize <skill>'s evals.json".

## Contents

| Section             | Line |
|---------------------|------|
| When This Applies   | 27   |
| Modes               | 45   |
| Procedure           | 58   |
| Collection Targets  | 154  |
| What Does Not Apply | 164  |

Read only the sections relevant to the task.

## When This Applies

The target is a named directory carrying a `SKILL.md`.

A request whose target is this repository stays in maintenance mode per `process/skill-maintenance.md` - self-upkeep routes to `process/skill-housekeeping.md` or `process/self-healing.md`.

A request to tighten the prose of a skill's documents without restructuring routes to `process/document-optimization.md`.

A request to repair a defect or misfiring trigger routes to `process/skill-healing.md`, and a general cleanup, drift, or deduplication request routes to `process/project-housekeeping.md`.

Classify the target's layout per the table in `process/project-housekeeping.md` - collection, astra member, spec skill, plugin package, or foreign - before anything else.

A request naming a single surface - "only the evals", "just the description" - scopes the whole run to that surface: measurement, findings, and mutations stay inside it and every other surface reports out of scope.

A foreign target receives a proposal report only, never a mutation.

The target's own rules govern its files - this procedure governs how the optimization itself is done.

## Modes

The run resolves its question surfaces through `process/decision-modes.md`:

- Interactive (default) - the findings report and the apply gate ask.
- Autonomous - evidenced recommendations resolve inline with a `Decisions:` list.
- Fully autonomous - no question surface, unresolvable gates skip with their dependents and the run reports partial.
- Verbose - every finding additionally reports evidence and rejected alternatives.

No mode grants permission to delete, overwrite, commit, or publish.

Mutations are separately gated actions.

## Procedure

The run is a governed loop: measure, diagnose, plan, apply, verify, report.

Stages 1-4 are read-only - nothing mutates before the plan resolves.

### 1. Intake

Record the operation, mode, target path, resolved layout, and resolved scope in a run ledger at `work/<YYYY-MM>/<YYYY-MM-DD>/optimize-run-<id>/state.json` inside this repository's gitignored workspace.

Record any request-carried directives - "keep the description under 500 chars", "never touch the templates" - which outrank pattern defaults.

### 2. Measure

Run `python3 <skill-root>/scripts/audit-skill.py --load-profile <target>`.

Validate each package with `python3 <skill-root>/scripts/validate-skill.py <package> --profile astra` for the managed layout or `--profile spec` for a portable package.

For plugin and collection roots, use the owner checks and the collection checks in `process/project-housekeeping.md`.

When the evals surface is in scope, run `python3 <skill-root>/scripts/compact-evals.py <target>` as well.

When the run covers resource documents, also run `python3 <skill-root>/scripts/check-contents.py <target>` - its FAIL lines evidence stale or wrongly shaped Contents anchors, and its NOTE lines mark name-only maps the convention legitimately carries.

The load profile's `section_maps` report marks each long resource file's map state - `none` entries without an `exempt` reason surface in diagnosis as `missing-section-map` findings, and the largest-block measurements evidence `oversize-section` findings.

Record the baseline surfaces the profile reports: `description_chars`, router bytes and lines, per- `## ` section bytes, per-directory totals, and index presence, plus the baseline validation verdict.

An evals-scoped run records `entries`, `expectations`, `bytes`, and the compaction candidates instead of the load profile.

Record each surface's estimated tokens alongside the byte counts at roughly four characters per token - the budgets in `references/skill-hygiene.md` are stated in tokens while the profile reports bytes.

Derive every routed operation's required file set - the routed procedure plus the resources it and the files it names call for - and record each route's load set in the ledger.

Diagnosis checks the recorded sets for completeness and over-breadth as `load-set-gap` findings, and the verify stage re-resolves them.

When the host exposes per-run load evidence, record the observed loaded-file set in `state.json` - those ledger records are the only telemetry the `hot-resource` and `cold-resource` classes gate on.

### 3. Diagnose

For router or procedure changes, record the affected phase and its prerequisites using the Operation Review in `references/instruction-patterns.md`.

Load `references/optimization-patterns.md` - it defines the load-surface model, the finding classes, the restructure patterns, and the layout variants.

Classify every surfaced issue by finding class, and assign each a confidence per the matrix in `references/skill-hygiene.md`.

Rank findings by the bytes a route actually loads, not by corpus size.
Removing a duplicate between files that never load together saves maintenance effort, not context - report it as such.
On a large target, read-only scouts may inventory separate areas. Verify each surprising or convention-breaking scout claim against the target's rules before planning on it.

The evals finding classes apply when the evals surface is in scope - entry merges and suite compaction always take human approval per the apply-gate table.

Structure that the target's own contract mandates is not a finding - recorded variance resolves `FALSE_POSITIVE` the same way it does in housekeeping.

### 4. Plan

Produce the dry-run report: every finding, its class and confidence, the pattern that resolves it, the gate tier it requires, and the estimated byte and token delta per surface.

Present the plan per the interaction mode.

The plan closes with the apply-scope decision per `process/decision-modes.md`.

Present the findings or targets the user can approve and wait for any required reply.

A bare "audit" or "check" phrasing ends here - no mutation is proposed or applied without the plan's approval.

### 5. Apply

On approval, apply only the approved items, and only through this order:

1. Snapshot every file to be rewritten via `scripts/archive-skill.py snapshot <target> --archive-dir <dir> --apply` - the archive dir resolves per the target's own conventions.
2. Apply the edit, then re-read the changed file to confirm the change landed. Update any generation template and test fixture that mirrors the file in the same change.
3. Re-validate before the next mutation - the file may have changed since the diagnosis.

Removals are archived, never deleted.

A verbatim-vendored file never takes a local patch - its internal drift findings report as `vendored-drift`, and the fix lands upstream and re-syncs into the member.

### 6. Verify

Re-run `--load-profile` and the baseline validators on the mutated tree.

Attribute battery findings only after diffing them against the same checks run before the first mutation - a validator or editorial-battery FAIL that existed pre-edit is baseline state, reported separately, never a defect this run introduced.

Confirm the verification contract of `references/optimization-patterns.md` - every routed path resolves through the router or an index it names, every registered resource stays indexed, and no operation row, gate, or boundary was lost.

Re-trace the affected phases and verify that each prerequisite remains reachable before use.

Re-resolve each affected route's load set against the mutated tree - every routed operation still reaches its required files, and no route gained an unmediated hop.

Report behavioral evidence and estimated byte and token savings separately.

### 7. Report

Close with the delta report: before and after bytes and estimated tokens for the description, the router, and each touched directory, findings applied and skipped with reasons, snapshot identifiers and restore paths, validation results, and the `Decisions:` recap.

## Collection Targets

Per-member findings produce proposals inside each member's own repository, under the member's own governing documents - the collection never patches a member checkout on its own authority.

Shared-skeleton files inside a member - the contract-mandated procedure and contract files - are marked out of apply scope before findings classify.

The collection's member contract and its member-owned-areas list gate whether even a mechanical note on them is drift, so they stay proposals to the collection.

Collection-index findings mutate the root files only.

## What Does Not Apply

- No creation pipeline runs - optimization never gathers research, renders templates, or writes a new skill.
- No defect repair runs - a misfiring trigger is healing work, not diet work.
- Nothing commits, pushes, or publishes - version bumps and changelog entries follow the target's own versioning rules and stay uncommitted.
- Nothing hard-deletes - every removal is an archive with a restore path.
- A `Foreign` target yields a proposal report only - no mutations for layouts this skill does not govern.
