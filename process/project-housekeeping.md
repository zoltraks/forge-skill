# Skill Housekeeping

## Purpose

> **Scope:** The governed housekeeping procedure for an existing skill project or skill collection - inventory, drift, consistency, deduplication, cleanup

> **Key items:** target resolution, dry-run default, confidence gates, archive-before-mutate, collection member boundaries, audit log

This file defines the lifecycle-management path of operation mode: the agent audits and, on approval, reorganizes, optimizes, and cleans a named target.

Follow it for assessment, cleanup, or combined improvement requests against an existing skill or collection, including "assess and improve these skills" and "check my skills for drift".

A request to optimize a named skill's context cost - "optimize <skill>", "slim <skill>", "reduce <skill>'s token cost" - routes to `process/skill-optimization.md` instead.

## Contents

| Section             | Line |
|---------------------|------|
| When This Applies   | 28   |
| Modes               | 51   |
| Procedure           | 63   |
| Collection Targets  | 156  |
| Multi-Root          | 169  |
| What Does Not Apply | 177  |

Read only the sections relevant to the task.

## When This Applies

The target is a named directory.

A request whose target is this repository stays in maintenance mode per `process/skill-maintenance.md`, with one exception - a request that names the housekeeping operation explicitly runs it on this repository's files, still under the repository's own governing documents.

Classify the target before anything else:

| Target         | Signal                                                       |
|----------------|--------------------------------------------------------------|
| Collection     | Root `SKILL.md` plus `skills/<name>/` member directories     |
| Astra member   | `AGENTS.md`, the shared `process/` contracts, `scripts/` set |
| Spec skill     | `SKILL.md` plus optional resources, no member contract       |
| Plugin package | `.claude-plugin/plugin.json`                                 |
| Foreign        | None of the above - audit only, no mutation proposals        |

Astra members are judged against the shared contract plus recorded variance per `references/skill-hygiene.md`.

A target that carries no `SKILL.md` is not a housekeeping target.
Report it as out of scope rather than treating it as a source for a creation run.

The target's own rules govern its files - this procedure governs how the housekeeping itself is done.

## Modes

The run resolves its question surfaces through `process/decision-modes.md`:

- Interactive (default) - the audit report and every apply gate ask.
- Autonomous - evidenced recommendations resolve inline, and each resolution is reported in the decisions list.
- Fully autonomous - no question surface, every gate that cannot resolve is skipped with its dependents and the run is reported partial.
- Verbose - every finding additionally reports evidence, alternatives, and rationale.

No mode grants permission to delete, overwrite, commit, or publish.
Mutations are separately gated actions, and in fully autonomous mode an unapproved mutation is skipped and reported, never performed.

## Procedure

The run is a governed loop: detect, diagnose, plan, apply, verify, report.
Stages 1-4 are read-only - nothing mutates before the plan resolves.

### 1. Intake

Record the operation, mode, target path, and resolved layout in the review notes.
Use host scratch storage if a persistent ledger is useful. The installed skill can be read-only.

### 2. Inventory

Run `python3 <skill-root>/scripts/audit-skill.py <target>` - for multi-root discovery add `--discover` and load `references/platform-paths.md`.

When the target root carries no `SKILL.md` but holds independent skill package directories, record the root as a maintenance repository and audit each package directory explicitly rather than treating the root's invalid skill layout as a package defect.

Repository-level files enter the plan only when the approved scope includes repository maintenance.

The inventory records the index and each available member separately, with package hash, file and line counts, and estimated tokens. Record missing and unregistered members as coverage gaps. Keep missing checkouts out of execution and record whether their routes remain usable.

### 3. Audit

Load `references/skill-hygiene.md` for finding classes and `references/instruction-patterns.md` for the Operation Review.
Trace the affected routes, report any sampled scope, and include evidence for each finding.

**Evidence for portability and context**

- Use the [Agent Skills specification](https://agentskills.io/specification) for format requirements and the [creator guidance](https://agentskills.io/skill-creation/best-practices) for recommendations.
- Check the target host's primary documentation for discovery, invocation, path handling, and permissions. Consult [Claude Code](https://code.claude.com/docs/en/skills), [Codex](https://learn.chatgpt.com/docs/build-skills), or [DeepSeek Harness](https://deepseek-harness.github.io/deepseek-harness/reference/subsystems/skills) where applicable. Record the host and version examined when behavior is version-sensitive.
  When network access is unavailable or unapproved, use the local contract references and record the external specification or host-document check as skipped instead of claiming it.
- Trace a positive task, a near miss, and a bare activation from discovery through delivery.
  For a collection, add an explicit member request and a multi-operation request with a handoff.
  For each member, resolve the same task with that package alone and its target elsewhere.
- For each route record the selected operation, first requirement, files needed by phase, optional resources left deferred, and validation outcome. Use `--load-profile` for static size estimates.
  Record actual files read and token counts only when a host run exposes them.
- For host replay, use fresh sessions with the same prompts and allowed tools on the baseline and revised copies. Evaluate selection, read order, unnecessary loads, and the output separately.
  Follow the [Agent Skills eval guide](https://agentskills.io/skill-creation/evaluating-skills).

- Record portable conformance, Forge profile validation, and the owner's validator separately.
  Apply the collection checks below to collection indexes. Apply the resolved profile to members.
  Preserve raw diagnostics. Before proposing a repair, check whether the owner or collection records an exception. If the applicable contract is unclear, propose resolving ownership or documenting the variance instead of renaming files or migrating a schema on tool output alone.
- Mechanical findings come from the audit script: broken references, orphans, drift verdicts, token overruns, operations-surface absence, hidden Unicode channels.
  Known false-positive classes - workspace-direction references, external-root references, and convention-addressed records - surface as notes or advisories, not findings, per `references/skill-hygiene.md`.
- Semantic findings are agent work: contradiction tiers, gap classes, integrity classes, ownership violations, semantic dedup candidates, description and progressive-disclosure weaknesses.
  Recorded variance resolves per `references/skill-hygiene.md` - recorded in the member's own docs or a resolved collection contract classifies `FALSE_POSITIVE`, unrecorded divergence is a finding.
- Interaction-contract findings - a skill missing or partially carrying question-surface rules - load `references/interaction-contract.md` for the detection classes and per-layout repair shapes.
- Placeholder-consistency findings - prescriptive prose naming a concrete directory path where the skill records naming-convention variance - classify per `references/skill-hygiene.md`.
- Classify every finding `HIGH`, `MEDIUM`, or `FALSE_POSITIVE` per the confidence matrix.

### 4. Plan

Produce the dry-run report with one row per repair.
Separate confirmed defects, optional improvements, and tool diagnostics resolved as documented variance.
Include each reviewed target even if it has no confirmed defect.

| Proposal field | Required detail                                                                        |
|----------------|----------------------------------------------------------------------------------------|
| Evidence       | Location, applicable rule, observed behavior or static trace, and confidence           |
| Change         | Owning repository, files or procedure to change, and smallest useful fix               |
| Priority       | Required reading, authority, and behavioral correctness first. Context savings second. |
| Acceptance     | Observable result, positive and adjacent cases as relevant, and checks to rerun        |
| Apply gate     | Required decision, dependencies, and snapshot or rollback scope                        |

For a phased workflow, state what must be read before the dependent action and what stays deferred.
For a tooling discrepancy, include a failing fixture and a valid adjacent case when practical.
Distinguish proposed verification from checks actually run.

Present the plan per the interaction mode. An assessment-only request ends here.
For a combined request, apply fixes already authorized within the stated change scope after the baseline and plan are recorded. Ask at any unresolved material choice or approval gate.

### 5. Apply

On approval, apply only the approved items, and only through this order:

1. Snapshot every file to be removed or rewritten via `scripts/archive-skill.py snapshot <target> --archive-dir <dir> --apply` - the archive dir resolves per the target's own conventions (`work/` for astra-convention targets, a user-named directory otherwise).
2. Apply the edit, then re-read the changed file to confirm the change landed - never trust a substitution tool's exit status.
3. Re-validate before the next mutation - the file may have changed since the audit.

Ownership duplicates become short pointers to the single owner.
Removals are archived, never deleted. A mutation whose snapshot fails does not run.

### 6. Verify

Re-run `scripts/validate-skill.py` and the audit script on the mutated tree.
Re-trace each changed route and compare it with the audit evidence.
For behavior changes, replay affected scenarios and record the actual result separately.

For every archived item, exercise the round trip once - `archive-skill.py list` resolves the snapshot and a `restore` dry-run confirms the recorded restore path - before marking the item pruned.

### 7. Report

Close with the audit log: findings and their classes, items applied, items skipped and why, the snapshot identifiers and restore paths, validation results, and the `Decisions:` recap per `process/decision-modes.md`.

## Collection Targets

A collection adds index-level checks on top of per-member audits:

- The roster table in the index `SKILL.md` matches the member directories one to one, and the `README.md` tree mirrors them.
- Recorded pins match member checkouts, per the collection's own synchronization rules - a member ahead of its pin is a pending re-pin to report, never a checkout to rewind.
- Collection documents carry a single version source per the collection's versioning rules.

Member mutations obey the target collection's membership contract and each member's own rules.
Record the owning repository on every finding. For a submodule, authorized member edits run with that checkout as the working tree. Root edits and member edits retain separate validation, version records, and proposed commits. Update collection pins only after the member commits exist and the collection authorizes the re-pin. Tracked members follow the single repository's rules.

For shared instructions, identify the collection-owned contract change first, then apply authorized local updates through each affected member's maintenance entry point. Keep member runtime paths within the package and cross-member handoffs in the collection router.

## Multi-Root

A `--discover` inventory scans the platform roots table in `references/platform-paths.md`.

Cross-root findings are reported per that file's precedence and discovery rules - exact duplicates name the redundant copies, divergent copies name the hashes and timestamps so the human can pick the canonical one.

Archiving a platform copy respects the platform's load semantics - a cleanup that ignores read depth or first-file-wins can break resolution even when the canonical skill is intact.

## What Does Not Apply

- No creation pipeline runs - housekeeping never gathers research, renders templates, or writes a new skill.
- No session review runs - findings land through the apply gate, not the review procedure.
- Nothing commits, pushes, or publishes - version bumps and changelog entries follow the target's own versioning rules and stay uncommitted.
- Nothing hard-deletes - every removal is an archive with a restore path.
- A `Foreign` target yields an audit report only - no mutation proposals for layouts this skill does not govern.
