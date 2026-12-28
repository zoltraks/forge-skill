# Templates

## Purpose

> **Scope:** Index of the generation skeletons and the canonical output-path map

> **Key items:** template sets, placeholder vocabulary, render contract

Templates render through `scripts/render-templates.py` with a context document the agent writes from verified evidence.

A `{{placeholder}}` is a named value, never logic - the renderer is a substitution engine.

## Sets

| Set           | Target                                             |
|---------------|----------------------------------------------------|
| `single`      | One complete member skill tree (`astra` profile)   |
| `spec`        | One minimal spec-conformant skill (`spec` profile) |
| `plugin`      | Claude Code plugin manifest packaging              |
| `marketplace` | Claude Code marketplace catalog entry              |
| `collection`  | A collection index beside member skills            |

## Single Set - Template To Output Map

| Template                          | Output path                     |
|-----------------------------------|---------------------------------|
| `skill-router.template`           | `SKILL.md`                      |
| `skill-agents.template`           | `AGENTS.md`                     |
| `skill-readme.template`           | `README.md`                     |
| `skill-changelog.template`        | `CHANGELOG.md`                  |
| `skill-license.template`          | `LICENSE.md`                    |
| `skill-gitignore.template`        | `.gitignore`                    |
| `instructions-index.template`     | `instructions/README.md`        |
| `skill-activation.template`       | `process/skill-activation.md`   |
| `exchange-procedure.template`     | `process/json-exchange.md`      |
| `operation-timing.template`       | `process/operation-timing.md`   |
| `context-usage.template`          | `process/context-usage.md`      |
| `agent-common.template`           | `process/agent-common.md`       |
| `agent-portable.template`         | `process/agent-portable.md`     |
| `agent-codex.template`            | `process/agent-codex.md`        |
| `agent-claude.template`           | `process/agent-claude.md`       |
| `agent-devin.template`            | `process/agent-devin.md`        |
| `operation-catalog.template`      | `process/operation-catalog.md`  |
| `review-procedure.template`       | `process/session-review.md`     |
| `knowledge-transfer.template`     | `process/knowledge-transfer.md` |
| `decision-modes.template`         | `process/decision-modes.md`     |
| `skill-maintainer.template`       | `process/skill-maintenance.md`  |
| `skill-docs-index.template`       | `docs/README.md`                |
| `skill-contributing.template`     | `docs/CONTRIBUTING.md`          |
| `skill-style.template`            | `docs/STYLE.md`                 |
| `skill-maintenance.template`      | `docs/MAINTENANCE.md`           |
| `skill-versioning.template`       | `docs/VERSIONING.md`            |
| `parallel-execution.template`     | `process/parallel-execution.md` |
| `skill-housekeeping.template`     | `process/skill-housekeeping.md` |
| `self-healing.template`           | `process/self-healing.md`       |
| `skill-development.template`      | `process/skill-development.md`  |
| `skill-update.template`           | `process/skill-update.md`       |
| `skill-security.template`         | `docs/SECURITY.md`              |
| `skill-evaluation.template`       | `evals/evals.json`              |
| `platform-install-notes.template` | `platform/README.md`            |
| `skill-updater.template`          | `scripts/check-update.py`       |
| `skill-validator.template`        | `scripts/validate-skill.py`     |
| `skill-run-evals.template`        | `scripts/run-evals.py`          |
| `skill-check-all.template`        | `scripts/check-all.py`          |
| `skill-check-all-config.template` | `scripts/check-all.json`        |

The agent-written files beside them - `process/README.md`, `scripts/README.md`, domain `process/` and `references/` files - come from the rule map, not templates.

The platform notes emit only mechanics verified for generation.
The eval runner is a manual-harness scaffold and never calls a model API.

## Spec Set - Template To Output Map

| Template                            | Output path            |
|-------------------------------------|------------------------|
| `specification-router.template`     | `SKILL.md`             |
| `specification-readme.template`     | `README.md`            |
| `skill-license.template`            | `LICENSE.md`           |
| `specification-evaluation.template` | `evals/evals.json`     |
| `skill-gitignore.template`          | `.gitignore`           |
| `platform-install-notes.template`   | `platform/README.md`   |
| `skill-run-evals.template`          | `scripts/run-evals.py` |

The `spec` set emits the portable spec-conformant package - no member-contract files.

Domain directories are written by the agent beside the rendered set.

## Plugin Set - Template To Output Map

| Template                   | Output path                  |
|----------------------------|------------------------------|
| `plugin-manifest.template` | `.claude-plugin/plugin.json` |

The `plugin` set renders into a plugin root whose `skills/<name>/` payload is a separate `spec` render.
That payload carries the same platform notes and manual eval scaffold as every other `spec` render.

The plugin packaging wraps the skill and never rewrites it.

## Marketplace Set - Template To Output Map

| Template                      | Output path                       |
|-------------------------------|-----------------------------------|
| `plugin-marketplace.template` | `.claude-plugin/marketplace.json` |

The `marketplace` set renders into a marketplace root - a separate directory that lists plugin sources by path.

## Report Set - Template To Output Map

| Template                       | Output path                |
|--------------------------------|----------------------------|
| `intake-report.template`       | `intake-report.html`       |
| `intake-report-arc42.template` | `intake-report-arc42.html` |

The `report` set holds the HTML pages `scripts/trace-intake.py` fills - `intake` is the default dashboard style and `arc42` the twelve-section style.

The tool writes the file the request names, and the map entries keep both templates under the renderer self-test.

## Collection Set - Template To Output Map

| Template                              | Output path                  |
|---------------------------------------|------------------------------|
| `collection-router.template`          | `SKILL.md`                   |
| `collection-readme.template`          | `README.md`                  |
| `collection-agents.template`          | `AGENTS.md`                  |
| `collection-contract.template`        | `process/member-contract.md` |
| `collection-review.template`          | `process/session-review.md`  |
| `collection-synchronization.template` | `process/synchronization.md` |
| `collection-gitmodules.template`      | `.gitmodules`                |

The collection root also renders the timing, context, JSON exchange, and agent-profile files from the single set for its development readiness report.

Each collection member renders the full `single` set into its own `skills/<name>/` directory, located per the membership model in `process/skill-template.md` Collection Mode.

The `collection-gitmodules` output is emitted only for `submodule` collections - a `tracked` run drops the staged `.gitmodules` and records the decision.

## Placeholder Vocabulary

| Placeholder               | Source                                                                 |
|---------------------------|------------------------------------------------------------------------|
| `skill-name`              | Validated slug matching the target directory                           |
| `skill-title`             | Title Case display name                                                |
| `skill-purpose`           | One-line purpose sentence                                              |
| `skill-description`       | Frontmatter description                                                |
| `skill-version`           | Initial version - `0.1.0`                                              |
| `skill-author`            | Target's author convention, never guessed                              |
| `year`                    | License year                                                           |
| `trigger-keywords`        | Grouped trigger phrase list                                            |
| `operations-table`        | Operations table body rows (see table contract below)                  |
| `operation-catalog-table` | Complete `Operation &#124; Family &#124; What it covers` catalog table |
| `resource-rows`           | Resource Map rows for the skill's domain directories                   |
| `parameter-rows`          | Extra parameter-catalog rows                                           |
| `collection-name`         | Collection slug                                                        |
| `collection-title`        | Collection display name                                                |
| `collection-description`  | Collection frontmatter description                                     |
| `collection-purpose`      | Collection purpose line                                                |
| `member-table`            | Collection member roster rows                                          |
| `gitmodules-entries`      | `.gitmodules` section blocks - `submodule` membership only             |
| `membership-prose`        | Router paragraph describing the collection's membership model          |
| `membership-hint`         | Router enablement hint shown for an absent member                      |
| `membership-rule`         | AGENTS membership bullet under Adding a Skill                          |
| `membership-install`      | README Installation section body                                       |
| `membership-tree`         | README directory-tree comment for `skills/`                            |
| `membership-contract`     | member-contract opening block describing the model                     |
| `membership-update`       | member-contract tracked-member upstream resolution                     |
| `membership-sync`         | synchronization scope note per membership model                        |
| `workflow-steps`          | Spec router's ordered procedure list                                   |
| `resource-listings`       | Spec router's on-demand resource bullets                               |
| `plugin-name`             | Claude Code plugin slug                                                |
| `plugin-version`          | Plugin version string                                                  |
| `plugin-description`      | Plugin manifest description                                            |
| `plugin-author`           | Plugin author name                                                     |
| `marketplace-name`        | Claude Code marketplace slug                                           |
| `plugin-source-path`      | Plugin path relative to the marketplace root - never contains `..`     |

## Table Placeholder Contract

A table-typed value supplies body rows only when its template slot already carries a
`| header |` + `|---|` header pair - `operations-table`, `resource-rows`, `member-table`
and `parameter-rows` in `skill-router`, `skill-readme` and `skill-activation` all work
this way.
A slot with no header of its own, like `{{operation-catalog-table}}` in
`operation-catalog`, takes a complete table including its header - and it carries a
different schema (`Operation | Family | What it covers`) than the router's two-column
`Request | Route` rows, which is why they are separate placeholders.
Supplying a full table either way is safe - the renderer strips a duplicated header
block when the template already emitted one, so generated output never doubles a header.

The machine-readable map is `templates/map.json`.

Keep both in sync per `docs/MAINTENANCE.md`.
