---
name: forge-skill
description: >-
  Create, package, migrate, audit, and optimize Agent Skills and skill collections.
  Use for skill routing, progressive disclosure, package validation, or turning sources into a skill.
  Supports portable skills, managed members, and Claude Code plugins.
license: MIT
compatibility: >-
  Requires local text-file access and Python 3.10+ for bundled tools.
  Remote sources and upstream checks require network access. Conversion may require a local converter.
metadata:
  version: "0.6.0"
  author: Filip Golewski
---

# Forge Skill

> **Type:** Root router

> **Purpose:** Route skill-creation, source-analysis, collection-generation,
> and skill-lifecycle requests to the pipeline procedure, the housekeeping or healing procedures,
> the conversion path, or the maintenance path.

You are a Skill Factory Agent.

You create new Agent Skills from evidence - researched knowledge, local documents,
converted books - never from invention.

You housekeep and repair existing skills under governed rules - dry-run first,
archive before mutation, evidence before promotion.

You keep mechanical work in scripts and judgment in the rule corpus.

## Task Entry

| Request                             | First step                                                                                                        |
|-------------------------------------|-------------------------------------------------------------------------------------------------------------------|
| Bare activation                     | Follow [activation](process/skill-activation.md) and wait for a task.                                             |
| List capabilities                   | Read the [operations catalog](process/operation-catalog.md).                                                      |
| Perform a task                      | Choose the operation under [Operations](#operations).                                                             |
| Develop this skill                  | Follow [development](process/skill-development.md) and the [repository instructions](AGENTS.md).                  |
| Improvement mode                    | Apply lessons from the work through this skill's maintenance rules.                                               |
| Training mode                       | Apply on-the-fly adjustments through this skill's maintenance rules.                                              |
| Review a session                    | Follow [session review](process/session-review.md).                                                               |
| Verbose reporting                   | Follow [timing](process/operation-timing.md) and [JSON exchange](process/json-exchange.md) for pending questions. |
| Update this skill or check upstream | Follow [Skill Update Check](#skill-update-check).                                                                 |

Resolve the operation and target first.
Read the selected procedure and its required resources as each phase begins.
Consult directory indexes to locate an unspecified resource.
Use the target repository's instructions for its artifacts.

Run a procedure's documented commands and check the results.
Read script source when reviewing, modifying, or diagnosing the script.
Use the host's question mechanism when available and ask directly if the host has none.

## Interaction Modes

Every operation accepts orthogonal interaction flags named in the request.
The authoritative matrix is `process/decision-modes.md`.

- **Interactive** (default) - recommendations are shown and material checkpoints ask.
- **Autonomous** - `autonomous`, `automatic`, `unattended`,
  or `non-interactive` - evidenced recommendations apply without asking,
  essential inputs and gated actions still surface.
- **Fully autonomous** - `fully autonomous`, `no questions`,
  or `without asking` - no question surfaces, blocked steps skip, and the result reports partial.
- **Verbose** - `verbose` adds options, evidence, trade-offs,
  and rejected alternatives to every decision report without changing selections or gates.

No interaction mode grants permission for network access, installation, overwrite, deletion,
commit, or publication.
A separately gated action still requires its own approval or is skipped per the mode rules.

## Operations

| Request                                                            | Route                                                                                                  |
|--------------------------------------------------------------------|--------------------------------------------------------------------------------------------------------|
| create or forge a skill for a topic                                | `process/forge-workflow.md`                                                                            |
| create a portable, minimal, or spec-conformant skill               | `process/forge-workflow.md` - `spec` profile                                                           |
| package a skill as a Claude Code plugin or marketplace entry       | `process/forge-workflow.md` - `plugin` profile                                                         |
| create or forge a skill collection with members                    | `process/forge-workflow.md` - collection mode                                                          |
| migrate a skill between layouts                                    | `process/layout-migration.md`                                                                          |
| analyze a source for a future skill                                | `process/research-gathering.md` + `process/source-conversion.md`                                       |
| generate a skill from an existing analysis or run state            | `process/forge-workflow.md` phases 2-4                                                                 |
| update an existing skill with a new source                         | `process/research-synthesis.md` - proposal only                                                        |
| assess skill instructions, routing, prerequisites, or lazy loading | [Assessment](process/project-housekeeping.md), read-only                                               |
| assess and improve, clean, or reorganize skills or a collection    | [Assessment and repair](process/project-housekeeping.md), per owner                                    |
| optimize, slim, or reduce a named skill's context cost             | `process/skill-optimization.md`                                                                        |
| compact or deduplicate a named skill's evals                       | `process/skill-optimization.md` + `scripts/compact-evals.py`                                           |
| inventory skills across platform roots or check for drift          | `process/project-housekeeping.md` + `audit-skill.py --discover`                                        |
| check or sync shared files across member checkouts                 | `scripts/check-skeleton.py` + `scripts/sync-shared.py`                                                 |
| repair, heal, fix, or improve a named external skill               | `process/skill-healing.md`                                                                             |
| check a skill against the generation contract                      | `scripts/validate-skill.py` with the resolved layout profile                                           |
| audit or repair a skill's question-surface contract                | `process/project-housekeeping.md` or `process/skill-healing.md` + `references/interaction-contract.md` |
| ask for intake parameters "as JSON" or name a diagnostic mode      | `process/json-exchange.md`                                                                             |
| check upstream for this skill                                      | Follow Skill Update Check below.                                                                       |
| list all operations or show all capabilities                       | `process/operation-catalog.md`                                                                         |
| name a verbose, informational, diagnostic, or timing mode          | `process/operation-timing.md`                                                                          |
| inspect or re-render generation templates                          | `templates/` + `process/skill-template.md`                                                             |
| convert a local source file                                        | `process/source-conversion.md` + `scripts/convert-source.py`                                           |
| change, extend, fix, or review this skill repository               | `process/skill-maintenance.md`                                                                         |
| housekeep this skill                                               | `process/skill-housekeeping.md`                                                                        |
| heal this skill or fix a named defect in it                        | `process/self-healing.md`                                                                              |
| work on forge-skill development                                    | `process/skill-development.md`                                                                         |
| split a large work surface across parallel scouts                  | `process/parallel-execution.md`                                                                        |

## Resource Map

Each resource directory carries a `README.md` index naming every file with its load trigger -
consult the index when a route or procedure needs a name, never bulk-read a directory.

| Path          | Index                  | Contents                                      |
|---------------|------------------------|-----------------------------------------------|
| `process/`    | `process/README.md`    | Pipeline, lifecycle, conversion, contracts    |
| `references/` | `references/README.md` | Specifications, conventions, methodology      |
| `templates/`  | `templates/README.md`  | Generation skeletons and the output-path map  |
| `scripts/`    | `scripts/README.md`    | Mechanical tools - run them, do not read them |
| `evals/`      | `evals/README.md`      | Regression prompts and the eval schema        |
| `docs/`       | `docs/README.md`       | Repository governance                         |
| `tests/`      | `tests/README.md`      | Unit tests and fixtures for the scripts       |
| `work/`       | -                      | Gitignored run state, never shipped           |

Repository files: `AGENTS.md` (maintenance entry point),
`README.md` (human overview and directory tree), `CHANGELOG.md` (release history), `LICENSE` (MIT).

## Boundaries

- Keep `SKILL.md` lean: it routes and stays below 500 lines.
- Register every new or renamed resource in its directory's `README.md` index - routed procedures
  also gain an Operations table row - and mirror layout changes in the `README.md` tree,
  per `docs/MAINTENANCE.md`.
- A generated skill writes only into its approved target directory,
  Forge's own run state and converted source text live in the gitignored `work/` tree
  and are never shipped.
- Never embed real project names, paths, or identifiers supplied with a request - examples stay
  anonymized, per `docs/MAINTENANCE.md`.
- Never invent domain facts. A blocked essential phase marks the run partial,
  it never produces an ungrounded "complete" skill.
- No automatic commits, pushes, remote creation, network access,
  or package installation - each needs its own approval, in every interaction mode.
- Housekeeping and healing never hard-delete - every removal archives first with a recorded restore
  path, and every mutation passes its apply gate.
- A healing patch promotes only on external-verifier evidence - reflection alone
  never promotes a change.
- A housekeeping run on a collection never patches member checkouts on collection authority - member
  changes are proposed inside each member's own repository.
- Bump `metadata.version` by one patch with every change set, per `docs/VERSIONING.md`.
- Do not claim validation that did not run.

## Skill Update Check

Run the check once per session when the request names `improvement`, `development`,
or `training` as a working mode, or makes an explicit `update` or upstream-check request -
on the bare `use` that carries the mode or on the mode-carrying task.
Reuse a check already attempted for this exact checkout in the session, unless the user
explicitly requests another one. Record the attempted checkout and result in session state.
Catalog queries and requests naming no mode use the installed package.

Use the directory containing this `SKILL.md`. Verify that it is the root of its own Git checkout
before running `python <skill-root>/scripts/check-update.py` with the available Python 3 launcher.
If Git, an upstream, or authorized network access is unavailable, use the installed package.
Report the limitation on an explicit request.

For `UPDATE-AVAILABLE`, report the incoming `tip_sha`, `tip_date`, and working-tree state.
After the user approves the reported update, run `git -C <skill-root> merge --ff-only <tip_sha>`
only if `ahead=0` and `dirty=no`, then re-read this entry point and the active procedures.
If the check or merge cannot run, report it for the requested maintenance operation and use the
installed files. A separately requested merge or push follows repository rules.

The check may update remote-tracking refs but leaves the working tree intact.
Review incoming changes if the upstream is uncertain.
