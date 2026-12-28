# Skill Template Contract

## Purpose

> **Scope:** What a generated skill contains - the file contract per layout profile and the fill rules

> **Key items:** astra, spec, and plugin contracts, template map, fill rules, compatibility matrices

This file defines the artifact Forge produces per layout profile - the profiles and selection rules live in `references/layout-profiles.md`.
The templates themselves live in `templates/`, the canonical template-to-path map is `templates/README.md`.

## Contents

| Section                                | Line |
|----------------------------------------|------|
| Astra Profile - The Member Contract    | 26   |
| Spec Profile - The Minimal Contract    | 61   |
| Plugin Profile - Claude Code Packaging | 78   |
| Collection Mode                        | 91   |
| Fill Rules                             | 104  |
| Compatibility Matrices                 | 120  |
| Render Discipline                      | 158  |

Read only the sections relevant to the task.

## Astra Profile - The Member Contract

| File / directory                | Required     | Template                     |
|---------------------------------|--------------|------------------------------|
| `SKILL.md`                      | yes          | `skill-router`               |
| `AGENTS.md`                     | yes          | `skill-agents`               |
| `README.md`                     | yes          | `skill-readme`               |
| `CHANGELOG.md`                  | yes          | `skill-changelog`            |
| `LICENSE.md`                    | yes          | `skill-license`              |
| `.gitignore`                    | yes          | `skill-gitignore`            |
| `instructions/README.md`        | yes          | `instructions-index`         |
| `process/skill-activation.md`   | yes          | `skill-activation`           |
| `process/json-exchange.md`      | yes          | `exchange-procedure`         |
| `process/operation-timing.md`   | yes          | `operation-timing`           |
| `process/context-usage.md`      | yes          | `context-usage`              |
| `process/agent-common.md`       | yes          | `agent-common`               |
| `process/agent-portable.md`     | yes          | `agent-portable`             |
| `process/agent-codex.md`        | yes          | `agent-codex`                |
| `process/agent-claude.md`       | yes          | `agent-claude`               |
| `process/agent-devin.md`        | yes          | `agent-devin`                |
| `process/operation-catalog.md`  | yes          | `operation-catalog`          |
| `process/session-review.md`     | yes          | `review-procedure`           |
| `process/knowledge-transfer.md` | yes          | `knowledge-transfer`         |
| `process/decision-modes.md`     | yes          | `decision-modes`             |
| `process/skill-maintenance.md`  | yes          | `skill-maintainer`           |
| `process/README.md`             | yes          | written by the agent         |
| `scripts/check-update.py`       | yes          | `skill-updater`              |
| `scripts/validate-skill.py`     | yes          | `skill-validator`            |
| `scripts/run-evals.py`          | yes          | `skill-run-evals`            |
| `scripts/README.md`             | yes          | written by the agent         |
| `docs/` (governance set)        | yes          | `skill-docs-index` + 5 files |
| `evals/evals.json`              | yes          | `skill-evaluation`           |
| `platform/README.md`            | yes          | `platform-install-notes`     |
| domain directories              | as evidenced | written by the agent         |

## Spec Profile - The Minimal Contract

| File / directory       | Required                     | Template                   |
|------------------------|------------------------------|----------------------------|
| `SKILL.md`             | yes                          | `specification-router`     |
| `README.md`            | recommended                  | `specification-readme`     |
| `LICENSE.md`           | recommended                  | `skill-license`            |
| `.gitignore`           | yes                          | `skill-gitignore`          |
| `evals/evals.json`     | when assertions are designed | `specification-evaluation` |
| `scripts/run-evals.py` | yes                          | `skill-run-evals`          |
| `platform/README.md`   | yes                          | `platform-install-notes`   |
| domain directories     | as evidenced                 | written by the agent       |

A spec skill carries no member-contract surface - no `AGENTS.md`, no `CHANGELOG.md`, no `docs/`, no shared `process/` procedures, and no Forge maintenance scripts.
The generated eval runner is a manual-harness scaffold, not a member-contract or maintenance tool.
Domain directories remain evidence-justified per `references/skill-anatomy.md`.

## Plugin Profile - Claude Code Packaging

| File / directory                  | Required        | Template             |
|-----------------------------------|-----------------|----------------------|
| `skills/<name>/` (spec skill)     | yes             | the `spec` set       |
| `.claude-plugin/plugin.json`      | yes             | `plugin-manifest`    |
| `README.md`                       | recommended     | written by the agent |
| `.claude-plugin/marketplace.json` | when publishing | `plugin-marketplace` |

The plugin root's manifest names the plugin and its metadata, and the payload is an unmodified spec render.
Render the `plugin` set into the empty plugin root before the `spec` payload, since the renderer refuses a non-empty target.
A marketplace request renders `plugin-marketplace` into a separate marketplace root.

## Collection Mode

A generated collection carries the index set - `collection-router`, `collection-readme`, `collection-agents`, `collection-contract`, `collection-review`, `collection-synchronization` - plus one complete single-skill generation per member.

Collections imply the `astra` profile - member skills are astra-shaped.

The run resolves one of two membership models at intake and records it in the run state's `inputs`:

- `submodule` - members are independently owned repositories pinned as git submodules.
  Member trees render into each member's own repository checkout, the `collection-gitmodules` template renders the registration snippet, and the delivery report names the pin and publish steps the user performs.
- `tracked` - members are tracked `skills/<name>/` directories inside the collection repository.
  Member trees render straight into the collection staging tree, no `.gitmodules` is emitted, and the generated membership placeholders record the tracked model throughout the index documents.

## Fill Rules

- The renderer substitutes `{{placeholder}}` values from `template-input.json` - the agent writes that file from verified evidence.
- Every context file carries the renderer's required keys - `skill-name`, `skill-title`, `skill-purpose`, `skill-description` - whichever set renders.
  A collection context aliases them to the collection values, while the `collection-*` keys carry the real text the index templates consume.
- Frontmatter follows `references/skills-specification.md`: `name` matches the directory slug, `description` states purpose and triggers within limits, `metadata.version` starts at `0.1.0` where the profile carries one.
- Every `astra` skill ships both autonomy modes in its router and `process/decision-modes.md`, even when its own procedures ask nothing - the modes are documented no-ops with identical safety semantics.
- An `astra` render treats knowledge transfer as a fixed shared operation: the generated router and operations catalog carry the `process/knowledge-transfer.md` route, the generated README and activation surfaces summarize it, and the agent-written `process/README.md` indexes the file. The domain `operations-table` value does not duplicate that fixed row.
- Platform emission stays evidence-bound: `platform/README.md` carries only mechanics verified for generation, and host-specific conversion artifacts whose field, value shape, or placement is unverified are omitted rather than guessed.
- The generated `scripts/run-evals.py` is a manual-harness scaffold only - it enumerates cases and arms and writes grading checklists, while the operator runs prompts and records outcomes with no model API calls.
- Scaffolded runner scripts take every output location as a required command-line argument and never embed workspace directory names - a hardcoded path breaks members whose boundary rules differ, and each generated skill names its own gitignored workspace.
- Router instructions follow `references/instruction-patterns.md`: procedures over declarations, calibrated prescriptiveness, defaults over menus.
- Author metadata comes from the target's convention or an explicit value - never guessed or hardcoded from Forge's own author.
- Generated prose follows the shipped style contract: one sentence per paragraph, unwrapped logical lines, tables aligned by source width.
- Runtime scratch belongs to the generated skill's own gitignored `work/`, never to Forge's workspace and never to a collection's.

## Compatibility Matrices

Phase 2 fills the matrix for the resolved profile before generation - every row must pass.

### Astra

| Check             | Requirement                                                                             |
|-------------------|-----------------------------------------------------------------------------------------|
| Router            | `SKILL.md` routes, frontmatter complete, under 500 lines                                |
| Shared procedures | activation, JSON exchange, session review, operation timing, knowledge transfer present |
| Decision modes    | both autonomy modes plus verbose documented                                             |
| Update check      | `check-update.py` present with shared verdict semantics                                 |
| Registration      | indexed in its directory `README.md`, routed ones in the router                         |
| Evals             | `evals/evals.json` valid, `skill_name` matches, manual runner scaffold present          |
| Naming            | two-word kebab-case rule files, `verb-object.py` tools                                  |
| Governance        | full `docs/` set present                                                                |
| Independence      | self-contained - no sibling paths, no Forge paths                                       |

### Spec

| Check        | Requirement                                                                               |
|--------------|-------------------------------------------------------------------------------------------|
| Frontmatter  | `name` and `description` per `references/skills-specification.md`                         |
| Router       | `SKILL.md` under 500 lines, routes to on-demand resources                                 |
| References   | every referenced path resolves inside the skill directory                                 |
| Evals        | `evals/evals.json` carries the canonical schema and pairs with the manual runner scaffold |
| Independence | self-contained - no member-contract files, no Forge paths                                 |

### Plugin

| Check     | Requirement                                                    |
|-----------|----------------------------------------------------------------|
| Payload   | `skills/<name>/` passes the spec matrix                        |
| Manifest  | `.claude-plugin/plugin.json` parses, names the plugin          |
| Packaging | the payload is unmodified - manifests only wrap, never rewrite |

A row that cannot pass carries a recorded reason and the run reports partial.

## Render Discipline

Templates render to a staging directory first, `scripts/validate-skill.py --profile <profile>` checks the stage, only a passing stage writes to the target.
`scripts/render-templates.py` owns the mechanical rules - placeholder resolution, path safety, overwrite protection.
