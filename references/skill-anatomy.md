# Skill Anatomy

## Purpose

> **Scope:** Required and optional components of a generated skill, per layout profile

> **Key items:** universal vs astra components, file roles, when a directory exists, minimum viable set, separation of concerns, test separation

This file is the checklist phase 2 designs against and `process/skill-template.md` enforces.

The layout profile decides which table applies - `references/layout-profiles.md` defines the profiles and the selection rules.

## Universal - Every Profile

| Component              | Role                                                                         |
|------------------------|------------------------------------------------------------------------------|
| `SKILL.md`             | Router - frontmatter, modes, triggers, operations                            |
| `README.md`            | Human-facing overview - recommended in `spec`, required in `astra`           |
| `LICENSE.md`           | License text - recommended in `spec`, required in `astra`                    |
| `.gitignore`           | Runtime-work exclusion in generated `astra` and `spec` packages              |
| `platform/README.md`   | Verified host-placement notes, never a host-specific conversion by guess     |
| `scripts/run-evals.py` | Manual paired-eval scaffold - no model API, agent launch, or skill execution |

Domain directories are evidence-justified in every profile:

| Component                 | Exists when                                                                                              |
|---------------------------|----------------------------------------------------------------------------------------------------------|
| `process/<task>.md`       | The domain has distinct procedures the router dispatches                                                 |
| `references/`             | Procedures consult reusable domain knowledge                                                             |
| `scripts/<verb>-<obj>.py` | Mechanical, repeatable work exists - never for reasoning                                                 |
| `templates/`              | The skill produces documents from skeletons                                                              |
| `assets/`                 | Static files the skill copies or serves                                                                  |
| `types/`, `languages/`... | Domain taxonomies - real evidence only                                                                   |
| `tests/`                  | The skill ships its own scripts worth testing - root directory, subdirectory containers like `fixtures/` |
| `evals/`                  | Always for `astra`, and for `spec` when assertions are designed, per `references/evaluation-design.md`   |

When the evidence carries documents a published standard shapes, `references/template-standards.md` defines the registration, detection, and conversion conventions the generated skill follows.

Evidence sometimes names domain-shaped directories - a source design that asks for `workflows/`, `scouts/` or `tests/` maps onto the canonical set instead of copying the names.
Workflows and role contracts live in `process/`, test fixtures and scenario matrices live in `evals/` or `tests/`, and the domain semantics survive in filenames inside those directories.
The recorded justification belongs in the run's architecture document.

A test surface that outweighs the runtime payload - large captured-output fixtures, a test file per tool, generated scenario matrices - separates into a sibling test package outside the shipped skill directory, so the distributed package stays lean while the tests still run against it.

The separation is a layout decision for test-heavy skills, never a mandate - a small skill keeps its `tests/` inside the package, and forced separation inflates it the way forced granularity does.

A generated skill ships no empty directory and no placeholder file "for later".

## Astra Profile Adds

The member contract on top of the universal set:

| Component                       | Role                                                           |
|---------------------------------|----------------------------------------------------------------|
| `AGENTS.md`                     | Maintenance entry point                                        |
| `CHANGELOG.md`                  | Release history                                                |
| `.gitignore`                    | Excludes the runtime `work/` tree and Python artifacts         |
| `process/skill-activation.md`   | Bare-activation standby contract                               |
| `process/json-exchange.md`      | Parameter exchange contract                                    |
| `process/operation-timing.md`   | Elapsed-time report contract                                   |
| `process/context-usage.md`      | Evidence-gated context line and context summary table contract |
| `process/operation-catalog.md`  | Operations surface contract - the canonical operations table   |
| `process/session-review.md`     | Improvement-routine contract                                   |
| `process/knowledge-transfer.md` | External-source knowledge extraction and adoption              |
| `process/decision-modes.md`     | Interaction-mode matrix                                        |
| `process/skill-maintenance.md`  | Self-maintenance intake                                        |
| `process/README.md`             | Procedure index                                                |
| `scripts/check-update.py`       | Explicit upstream check                                        |
| `scripts/validate-skill.py`     | Read-only validator                                            |
| `scripts/run-evals.py`          | Manual paired-eval scaffold                                    |
| `scripts/README.md`             | Tool index                                                     |
| `docs/` governance set          | STYLE, VERSIONING, MAINTENANCE, CONTRIBUTING, SECURITY, README |
| `evals/evals.json`              | Behavioral regression prompts                                  |

## Plugin Profile

A `plugin` package is a `spec` skill nested under `skills/<name>/` inside a Claude Code plugin root carrying `.claude-plugin/plugin.json`, plus an optional `.claude-plugin/marketplace.json` in a marketplace root - per `references/layout-profiles.md`.

## Minimum Viable Set

A minimal `astra` skill still carries every member-contract row - the shared contract is what makes it a collection member, and shrinking it breaks compatibility.

The specification's minimum is `SKILL.md` alone, while Forge's generated `spec` package adds the contract artifacts named in `process/skill-template.md` and domain directories still wait for evidence.

Every profile states its supported operations - `astra` members carry the catalog file, `spec` and `plugin` skills enumerate them in the router's operations table.

## Separation Of Concerns

Scripts do mechanical work: rendering, validation, conversion, fetching, state checks.
Rule files do reasoning: procedures, criteria, and judgment the agent applies.
Never write a script that "decides" or a procedure that re-implements what a script can verify deterministically.

The boundary is measured, not just principled - moving mechanical steps from inference into scripts has cut skill cost by roughly a quarter in published experiments while improving accuracy.

Bundled scripts are non-interactive, accept input via flags or stdin, document themselves through `--help`, and pin their dependencies, per the upstream guidance `references/skills-specification.md` condenses.

A bundled script that emits machine-readable output emits it deterministically - stable key order, formatting, and list ordering - so equal inputs produce byte-identical output a consumer can diff or cache.

A shape other artifacts consume carries a schema version that bumps when a consumed key is renamed or removed, so a downstream consumer fails loudly on a shape change instead of parsing silently wrong.

A repeatable mechanical operation ships as a script, never as procedure prose the agent re-derives - roster and table emission, drift checks, formatting, validation, and synchronization all qualify.

Repository facts that vary between projects - names, paths, member lists, thresholds, feature flags - live in a checked-in JSON configuration beside the tool, and the script holds only the mechanism.

A tool that serves more than one project takes every project fact from configuration or arguments, so hardcoded repository identity is a defect.

A tool shipped to several projects stays synchronized - a uniformity check or a documented sync procedure holds the copies identical, and drift is a defect.

Every shipped or changed script runs against a scratch fixture or the project's own suite before the change is reported done - a syntax check alone is not verification.

The same boundary applies to knowledge, not only work - conventions that matter only when adding or renaming files, such as naming rules, registration contracts, and validation checklists, live in `docs/MAINTENANCE.md`.
`SKILL.md` routes to them and never inlines them.
