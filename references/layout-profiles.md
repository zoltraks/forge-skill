# Layout Profiles

## Purpose

> **Scope:** The generation layouts Forge can emit and the hosts that consume each

> **Key items:** astra, spec, and plugin profiles, selection rules, harness discovery, portability

A layout profile is the combination of a template set, a file contract, and a validation profile.

Phase 0 resolves and records the profile, phase 2 designs against its file contract, phase 3 renders its template set, and phase 4 validates with the matching `--profile` of `scripts/validate-skill.py`.

## Contents

| Section                     | Line |
|-----------------------------|------|
| Profiles                    | 28   |
| Profile Contents            | 44   |
| Plugin Verification         | 65   |
| Harness Discovery           | 85   |
| Platform Extension Emission | 109  |
| Install Methods             | 125  |
| Special Files               | 135  |
| Portability Rule            | 146  |

Read only the sections relevant to the task.

## Profiles

| Profile  | Package                                                       | Consumed by                        |
|----------|---------------------------------------------------------------|------------------------------------|
| `astra`  | Full member contract per `references/astra-conventions.md`    | managed collection members         |
| `spec`   | Minimal spec package per `references/skills-specification.md` | Any spec-conformant agent host     |
| `plugin` | A `spec` skill inside Claude Code plugin packaging            | Claude Code plugin and marketplace |

The `astra` profile is the default - every existing generation rule assumes it unless the request says otherwise.

The `spec` profile applies when the request asks for a portable or minimal skill, names a non-astra host, or names the specification layout directly.

The `plugin` profile applies when the request names a Claude Code plugin or a marketplace package - it wraps a `spec` skill, never an `astra` tree.

An ambiguous profile ask resolves per the active interaction mode.

## Profile Contents

| File or directory                                                                                                         | `astra`      | `spec`       | `plugin`                |
|---------------------------------------------------------------------------------------------------------------------------|--------------|--------------|-------------------------|
| `SKILL.md`                                                                                                                | router       | router       | inside `skills/<name>/` |
| Domain dirs (`process/`, `references/`, `scripts/`, `assets/`)                                                            | as evidenced | as evidenced | inside `skills/<name>/` |
| `evals/evals.json`                                                                                                        | astra schema | spec schema  | inside `skills/<name>/` |
| `scripts/run-evals.py`                                                                                                    | yes          | yes          | inside `skills/<name>/` |
| `platform/README.md`                                                                                                      | yes          | yes          | inside `skills/<name>/` |
| `README.md`, `LICENSE.md`, `.gitignore`                                                                                   | yes          | yes          | inside `skills/<name>/` |
| Plugin-root `README.md`                                                                                                   | no           | no           | recommended             |
| `AGENTS.md`, `CHANGELOG.md`, `docs/`, shared `process/` contracts, `scripts/check-update.py`, `scripts/validate-skill.py` | yes          | no           | no                      |
| `.claude-plugin/plugin.json`                                                                                              | no           | no           | plugin root             |
| `.claude-plugin/marketplace.json`                                                                                         | no           | no           | marketplace root        |

A `spec` tree may carry any additional directories the evidence justifies - the profile drops only the astra member contract, not the domain payload.

The `plugin` profile renders in two passes: the `spec` set into `<plugin-root>/skills/<skill-name>/`, then the `plugin` set into the plugin root.

A marketplace request adds a third pass rendering the `marketplace` set into the marketplace root.

## Plugin Verification

The portable `spec` validation and the host-native plugin checks are separate evidence classes.
`scripts/validate-skill.py --profile spec` proves the embedded skill package, not the Claude Code plugin or marketplace packaging around it.

For a Claude Code plugin or marketplace, run `claude plugin validate <path>` and record its verdict as a separate host-validation result.
The host validator checks plugin and marketplace manifests, component files, reserved marketplace names, path containment, and marketplace-relative sources, and `--strict` turns tolerated warnings into failures.
A relative marketplace `source` resolves from the marketplace root and must not contain `..`.

Directory fallback validation of bare `.claude/skills`, `.claude/agents`, and `.claude/commands` content appeared in Claude Code v2.1.233.
The validator's MCP server checks require Claude Code v2.1.281 or later.

`claude plugin eval` is behavioral evidence, not schema validation, and it requires Claude Code v2.1.269 or later.
Its suite format is per-case files under the plugin's eval directory and is not interchangeable with the skill `evals/evals.json` contract.
By default each case runs three times in each arm, a case passes when its mean score reaches `--threshold` (1.0 unless changed), and the run compares the with-plugin arm against a no-plugin baseline.
A `tool_used: Skill` grader can measure whether the skill was selected, but it does not prove output quality on its own.
Eval runs and judge graders are real model calls, so Forge proposes the command and obtains explicit approval instead of running it as part of generation.

These facts were checked against [the plugin command reference](https://code.claude.com/docs/en/plugins/cli-reference.md), [the plugin manifest reference](https://code.claude.com/docs/en/plugins/manifest-reference.md), [the marketplace reference](https://code.claude.com/docs/en/plugins/marketplace-reference.md), [the plugin eval guide](https://code.claude.com/docs/en/plugin-evals.md), and [the Claude Code v2.1.233 changelog](https://raw.githubusercontent.com/anthropics/claude-code/v2.1.233/CHANGELOG.md) on 2026-12-07.

## Harness Discovery

The spec package is the portable unit - hosts differ only in where they look for it:

| Host           | Project-scope path         | Notes                                                         |
|----------------|----------------------------|---------------------------------------------------------------|
| Claude Code    | `.claude/skills/<name>/`   | User scope `~/.claude/skills/`, plugins via `.claude-plugin/` |
| GitHub Copilot | `.github/skills/<name>/`   | Also reads `.claude/skills/`                                  |
| Codex CLI      | `.agents/skills/<name>/`   |                                                               |
| Gemini CLI     | `.gemini/skills/<name>/`   |                                                               |
| Cursor         | `.cursor/skills/<name>/`   |                                                               |
| Antigravity    | `.agents/skills/<name>/`   | One-level scan, versioned package layout also supported       |
| Kilo Code      | `.kilo/skills/`            | `.agents/skills/` compatibility and config `skills` key       |
| OpenCode       | `.opencode/skills/<name>/` | Also reads `.claude/skills/` and `.agents/skills/`            |
| Devin          | `.devin/skills/<name>/`    |                                                               |

These paths come from the 2026-10 source survey - treat them as evidence, not law.

When the placement matters, verify against the host's current documentation, and record the checked source in the run ledger.

Hosts not in the table follow the same pattern under their own dot-directory - check `https://agentskills.io/clients` for the supported-product list.

Host-specific behavior belongs in `metadata` keys, never in custom top-level frontmatter fields - OpenCode's `opencode/slash` and `opencode/autoinvoke` entries are the pattern.

## Platform Extension Emission

Platform artifacts extend the portable package and never rewrite the canonical `SKILL.md`.
The `astra` and `spec` renders emit `platform/README.md` with verified `.agents/skills` placement guidance.
The `plugin` payload inherits the same file because it is a spec render inside `skills/<name>/`.

| Mechanic                                    | Status                          | Evidence boundary                                                                                                                            |
|---------------------------------------------|---------------------------------|----------------------------------------------------------------------------------------------------------------------------------------------|
| `.agents/skills` install layout note        | Emitted in `platform/README.md` | Antigravity verifies the workspace layout and one-level scan, and Kilo verifies `.agents/skills` compatibility                               |
| Antigravity `always_on` frontmatter variant | Not emitted                     | The Antigravity snapshot verifies YAML frontmatter and a valid rule `trigger`, but never names `always_on` as an Antigravity trigger value   |
| Kilo `kilo.jsonc` instructions snippet      | Not emitted                     | The Kilo snapshot verifies the `instructions` key in project or global `kilo.jsonc` and its precedence, but gives no value schema or example |
| Cursor `.mdc` export                        | Not emitted                     | No downloaded reference in the generation evidence packet verifies `.mdc` frontmatter or export semantics                                    |

A future host conversion ships only after cited host evidence verifies the exact field, value shape, install location, and activation semantics.
A host name in a request never licenses inference.

## Install Methods

| Method             | Mechanism                                                       |
|--------------------|-----------------------------------------------------------------|
| Direct placement   | Copy the package into the host's discovery path                 |
| Plugin marketplace | `.claude-plugin/marketplace.json` registry, install by name     |
| Registry CLI       | skills.sh and similar one-command installers                    |
| Git submodule      | Pinned external member repository                               |
| Tracked directory  | Member lives inside the collection repository as a tracked path |

## Special Files

Optional agent-facing files in a generated tree follow the uppercase entry-point family alongside `README.md`, `AGENTS.md`, and `SKILL.md`:

| File          | Role                                                                                                                                                          |
|---------------|---------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `REGISTRY.md` | A registry directory's selection file - the table resolving a selectable option to its entry, carrying the selection model itself rather than a content index |
| `INDEX.md`    | An optional per-directory index listing contents - adopted where a project records that navigation convention                                                 |

Both are optional - a directory carries them only when its role needs them, `README.md` remains the default directory index, and `REGISTRY.md` never replaces it.

## Portability Rule

Keep domain logic in scripts and rule files, keep harness glue thin and generated.

Hardcode sequential steps inside the skill rather than relying on a host's orchestration behavior - the same package performs differently across runtimes, and decoupled logic survives the variance.

A skill that only works when force-loaded is a design bug - its `description` must stand alone in every host.
