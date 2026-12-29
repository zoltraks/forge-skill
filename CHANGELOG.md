# Changelog

## [0.8.9] - 2026-12-29

### Added

- `references/skill-anatomy.md` gains the tooling contract in Separation Of Concerns: repeatable mechanical operations ship as scripts, repository facts live in a checked-in JSON configuration beside the tool, tools stay portable across repositories, shared copies stay synchronized, and every shipped or changed script runs against a fixture or suite before reporting done.
- `references/skill-hygiene.md` gains the `tooling-contract-gap` class so housekeeping and healing audits flag procedures that re-derive deterministic output by hand, scripts that hardcode repository facts, and drifted shared tool copies.
- `evals/evals.json` gains case 421 locking the script-plus-configuration design for a generated report table.

### Changed

- `references/astra-conventions.md` Repository Conventions and `process/forge-workflow.md` Phase 2 now state the same contract for generated members: mechanical operations design as script-plus-JSON-configuration pairs, never procedure steps the agent re-derives.

## [0.8.8] - 2026-12-26

### Added

- `references/mcp-integration.md` - the access-versus-know-how decision rule for MCP-versus-skill placement, the credential and tool-description anti-patterns, fully qualified MCP tool references, and SEP-2640 MCP-served-skills awareness, routed from the forge workflow's architecture phase.
- `references/evaluation-design.md` gains the model and host matrix: the paired eval protocol runs on every target model and host the user names with a five-host minimum matrix, and per-host divergences are recorded in the eval iteration notes rather than averaged away.
- `scripts/validate-skill.py` and `templates/skill-validator.template` gain an adversarial frontmatter audit covering instruction-like description text, hidden Unicode channels, ASCII homoglyph risks, and description and compatibility length enforcement.
- `process/forge-workflow.md` gains a risk-tier security-vetting gate over staged and final generated output, covering bundled scripts, network behavior, hardcoded credentials, filesystem escapes, safety-bypass directives, and MCP references before delivery.
- `templates/platform-install-notes.template` emits verified `.agents/skills` placement guidance into generated astra and spec skills, with plugin payloads inheriting the spec artifact, while unverified host conversion mechanics stay out.
- `templates/skill-run-evals.template` emits `scripts/run-evals.py`, a standard-library manual-harness scaffold that enumerates paired eval cases, creates with-skill and without-skill arm records, tracks arm state through `--mark`, and writes machine-readable grading scaffolds and checklists without model API calls.

### Changed

- `references/evaluation-design.md` loading is phase-scoped - phases 0-2 skip the Running Evals section, which first loads in phase 3 when behavioral cases run.
- `references/platform-paths.md` no longer treats `always_on` as verified Antigravity activation evidence, matching the downloaded customization-discovery boundary.
- `scripts/run-evals.py` and `platform/README.md` join the member surface as the canonical eval scaffold and install notes, the astra validator requires both artifacts, and generated check suites smoke the runner's `--list` surface.
- The generated spec layout now carries `.gitignore` so the manual eval scaffold's default `work/` output stays untracked.

## [0.8.7] - 2026-12-25

### Changed

- Instruction documents are condensed for agent context efficiency: the timing and context-usage procedures and their templates, `references/astra-conventions.md` section lists and context-evidence restatement, per-procedure mode and membership-model recaps, and router and hygiene prose.
- `process/skill-optimization.md` and `references/optimization-patterns.md` add per-route ranking of findings, verification of scout claims, mirrored template and fixture updates, and the shared-copy slimming pattern.

### Fixed

- `README.md` no longer repeats `evidence-gated` in the Verbose mode row.

## [0.8.6] - 2026-12-25

### Added

- `docs/MAINTENANCE.md` gains the Change Coverage section: a requested change, adjustment, improvement, or extension first checks for existing full or partial coverage and extends the owning rule rather than duplicating it.

### Fixed

- `CHANGELOG.md` again carries an entry for every shipped version - the missing `[0.8.5]` section is restored and this repair is recorded under `[0.8.6]`.

## [0.8.5] - 2026-12-25

### Added

- `templates/instructions-index.template` generates `instructions/README.md`, the member instructions-repository index for standalone agent instruction documents applied on demand - generation ships it with an empty inventory. Members register documents into it as they accrete, and pre-existing members adopt it electively.

### Changed

- Skill routing directs instruction-list and named instruction-application requests to the instructions index, documents inventory, on-demand application, and artifact conventions across the template map, operation catalog, and member contract, and adds generation evals for the route.

## [0.8.4] - 2026-12-17

### Changed

- Skill optimization guidance adopts the tiered agent-navigation policy: compact line-numbered maps for independently read operational references, selective notes for smaller independent resources, and deliberate no-map treatment for always-loaded, sequential, whole-read, and exempt artifact files.
- The shared contents checker recognizes localized Contents headings, resolves the owning skill root for single-file checks, and ignores nested fenced-code examples, while optimization regression expectations match the compact map policy.
- Hidden Unicode detector tables now record invisible characters as escape sequences rather than literal control characters.

## [0.8.3] - 2026-12-13

### Changed

- The skill hygiene reference gains a host adapter and delegated agent check class covering adapter metadata, agent pair contracts, boundary conflicts between a route and a read-only agent, sibling description overlap, phantom flags, and restated owners.

## [0.8.2] - 2026-12-10

### Changed

- Forge intake separates user-visible skill shape - single skill or router for multiple skills - from the implementation layout profile and output placement, treats singular create-a-skill wording as already shape-decided, and uses plain-language shape questions only when the requested shape remains ambiguous.
- Generated single and spec skills now use `LICENSE.md` as the standard license filename, with the template map, anatomy, validation contract, and regression expectations aligned.
- Generated check suites now skip the git-whitespace step outside a git repository instead of reporting a false failure.
- Commit-message guidance and generated skill templates now record the history-aware default contract: up to twenty recent subjects, `Version <version>` first for version updates, sentence punctuation rules, body separation, and no type prefixes or attribution trailers.

## [0.8.1] - 2026-12-09

### Added

- `scripts/trace-intake.py` models verification-control presence evidence - runner, lane names, lock and cleanup markers, CI, hooks, permissions, and evals - and reports a missing quick/standard/full split as a readiness finding.

## [0.8.0] - 2026-12-09

### Changed

- `scripts/check-contents.py` syncs the shared contents checker with deeper heading recognition, nearest-anchor selection, and generalized section wording.

## [0.7.8] - 2026-12-07

### Added

- Intake-analysis output-location discovery resolves target-owned report directories, versioned or dated grouping, revision and language naming, sibling artifact conventions, explicit user paths, and ambiguity questions before rendering.
- `scripts/trace-intake.py` gains `--target-name` for logical target labeling across the model and report.
- `scripts/audit-skill.py` reports hidden Unicode channels in audited package files, and housekeeping guidance covers multi-package skill repositories plus the offline external-evidence fallback.

### Fixed

- `scripts/trace-intake.py` no longer expands a `+name` read bundle when the local instruction negates it, and intake review guidance distinguishes missing host coverage from zero-cost efficiency and deliberate adapter duplication from automatic defects.
- `scripts/audit-skill.py --load-profile` ignores headings inside fenced Markdown blocks when measuring `SKILL.md` sections.

## [0.7.7] - 2026-12-07

### Added

- `scripts/trigger-rate.py` aggregates externally recorded trigger-run logs into train and validation rates and the best iteration without running an agent or model, while `evals/trigger-queries.json` ships Forge's own labeled positive and negative query suite. Routing, registration, tests, and evals cover the workflow.
- `references/skill-hygiene.md` adds third-party-skill security finding classes for hidden instructions, exfiltration, credential access, privilege use, supply-chain fetches, obfuscation, and hidden Unicode channels.

### Changed

- Trigger, evaluation, healing, instruction, intake, and platform guidance now carries re-verified 2026-12-07 evidence: measured trigger-eval construction, paired external verification, concise multi-module skill sizing, front-loaded descriptions without workflow steps, hook-or-script enforcement for must-hold rules, host-specific reserved names, and current Claude Code and Codex discovery or listing budgets.
- `process/context-usage.md`, `process/agent-common.md`, `references/astra-conventions.md`, and the context-usage, agent-common, and collection-contract templates strengthen occupancy reporting-only rules: context occupancy of any evidence class never drives simplification, scope narrowing, quality or verification reduction, pacing, or deferral, and a filling window is met by division into phases or scout delegation, never degradation.

## [0.7.6] - 2026-12-05

### Fixed

- `process/decision-modes.md`, `references/interaction-contract.md`, `templates/decision-modes.template`, and `evals/evals.json` treat a report ending on unapplied proposals as a pending proceed decision, require the interactive host question mechanism when available, and cover the behavior with a regression prompt. `scripts/audit-skill.py` treats host-consumed `agents/openai.yaml` metadata as consumed rather than orphaned, with regression coverage in `tests/test_audit_skill.py`.

## [0.7.5] - 2026-12-05

### Changed

- `process/operation-timing.md`, `process/context-usage.md`, `process/decision-modes.md`, `references/interaction-contract.md`, and the matching `templates/` keep task-named modes active through any gate or parameter replies that complete the task, require the timing sentence on responses that pause on a pending question or approval gate, and ask interactive gates through the host's question mechanism even when a prose plan or summary report precedes them.

### Fixed

- `scripts/validate-document.py` warns when a blank line splits a wrapped spaced-hyphen aside into a lowercase list item, and `scripts/validate-document.py` plus `scripts/reflow-prose.py` fix a duplicated word in their usage docstrings.

## [0.7.4] - 2026-12-05

### Changed

- The document battery is config-driven: `scripts/check-document.py` and `scripts/validate-document.py` read `scripts/document-checks.json` for the per-document configuration file, skill-root variable, repair tool, and optional checks, and name no other skill or its tools. This skill declares no optional checks, so those flags report SKIP.
- `process/intake-analysis.md`, `scripts/trace-intake.py`, `scripts/validate-skill.py`, and `templates/skill-validator.template` describe their conventions in their own words instead of naming another skill.
- `references/trigger-design.md` owns one description shape: a third-person what, a "Use when..." routing clause, a required when-not boundary, and the ~600 target, ~700 overrun, and 1024 hard limit. `references/optimization-patterns.md` cites it instead of restating a conflicting person rule, and the skill's own description gains its when-not boundary.
- `evals/evals.json` gains three near-miss negative cases - a general software audit, ordinary proofreading, and application code - each expected to be declined without naming another skill.

### Fixed

- `scripts/format-table.py` no longer carries an invalid `\|` escape in its docstring, which Python 3.13 warns about and later versions reject.
- `scripts/check-document.py` resolves `--baseline`, `--terms`, `--expect-map`, `--type`, `--language`, and `--skill-root` paths from the caller's directory instead of the document's folder.
- `scripts/check-contents.py` checks that a row naming a heading points at that heading, keeps non-ASCII letters when matching names, verifies `Ligne` and `Línea` line columns, and enforces row order by default.
- `scripts/check-document.py` gains `--exclude NAME` for directory sweeps and `--gated-only`, which skips the checks that cannot gate.
- `scripts/check-contents.py --fix` anchors rows that list sections above the Contents table, such as Purpose, instead of moving them onto a later heading, and a rewritten number keeps the cell's width.
- `scripts/check-contents.py` requires a row whose name resolves to a heading to point at that heading's exact line. The drift tolerance now applies only to rows no heading name matches.
- `scripts/format-table.py` prefixes each directory-mode finding with its file path, and `scripts/reflow-prose.py --unwrap` joins a flush-left line that continues a list item unless the document declares the `lazy_continuation` dialect.
- `scripts/validate-document.py` warns, without failing, when a code span opens on one line and closes on the next, since a later rejoin of the two lines can shift its backticks.
- The validation suite runs the document battery over the skill's own documents, and the shared and skill-owned prose semicolons it found are rewritten as sentence breaks.

## [0.7.3] - 2026-12-05

### Changed

- Clarify that an explicit user requirement to spawn scouts gates fallback when delegation fails, while agent-chosen parallelism may still continue sequentially.

## [0.7.2] - 2026-12-05

### Fixed

- Restore the missing `0.7.1` release entry so the changelog remains release-anchored to `metadata.version`.

## [0.7.1] - 2026-12-04

### Changed

- `scripts/check-all.py` becomes the canonical maintenance validation entry, with its coverage documented in the maintenance procedure.
- Document optimization strengthens its boundaries: instruction-source reporting, Git baseline checks, authorization handling for pre-existing changes, and utility-only correction and reapplication.
- Eval criteria and JSON wording receive matching corrections.

## [0.7.0] - 2026-12-03

### Added

- `process/document-optimization.md` - a staged prose-optimization procedure for the Markdown documents of a named skill or collection: classification with protected record, fixture, template, and human-facing classes, semantic-preservation and formatting-contract rules, conflict handling, an agent-written candidate and requirement trace per document, deterministic validation, atomic application, final verification, and a ten-section report.
- `scripts/optimize-docs.py` - the staged-write tool behind it, with `scan`, `plan`, `mark`, `check`, `apply`, `restore`, and `verify` commands, per-document briefs and a prioritized queue, protected-span and layout checks, hash-guarded atomic writes that restore encoding, BOM, line endings, final newline, and permissions, optional local tokenizer measurement, and no model or network calls.
- `tests/test_optimize_docs.py` and regression prompts covering the full cycle and the rejection gates.
- `optimize-docs.py propose` and the proposal gate - a per-document report of detected verbose phrases, filler words, role declarations, long sentences, repeated openings, and sentences duplicated within or across files, with line, technique, and estimated phrase saving. A run on this repository, or a request asking what would change, stops at the proposal for approval before any candidate.

### Changed

- Context reporting prints `Context usage is unavailable on this host.` once per session when no qualifying occupancy evidence exists, and later responses print no context element. Shared procedures, agent profiles, validators, evals, and fixtures carry the rule.
- `docs/STYLE.md` - a shell in-place editor such as `sed -i` under Git for Windows can rewrite CRLF to LF, so mechanical edits run through a Python script with `newline=""`.
- `SKILL.md`, `process/README.md`, `process/operation-catalog.md`, `scripts/README.md`, `tests/README.md`, and `README.md` route and register the new operation, and `process/skill-optimization.md` hands prose-only requests to it.
- Forge's own documents ran through the new optimizer: 31 documents take clarity edits - comma splices, prose semicolons, and over-long sentences split into one rule per line, and the redundant role declaration leaves `SKILL.md` - each passing the deterministic check and an independent semantic verification. Eighteen shared collection procedures, protected records, and already concise documents stay unchanged.

## [0.6.9] - 2026-12-02

### Changed

- Shared context reporting is evidence-gated and admits only authoritative user-visible occupancy output or explicitly supplied verbatim user-visible host output bound to the active session and capture point. Forge and generated Astra skills prohibit transcripts, rollouts, logs, internal usage metadata, cumulative accounting, and estimates as context evidence.
- Regression cases cover unavailable defaults, hidden pressure rejection, explicit single and adjacent snapshots, cumulative and estimate rejection, and missing adjacency.
- Interactive intake asks through the host even when JSON is also emitted. Explicit non-interactive intake waits for a reply without opening a host prompt, and both modes require an explicit answer at approval gates.
- Generated members and collections carry the updated interaction and session-review rules.
- Shared maintenance tooling is consolidated around the byte-vendored check-all engine, machine-readable update check, structural validator, reference checker, contents checker, and Markdown editorial battery. Member-specific scan policy now lives in versioned JSON configuration.
- `templates/skill-check-all.template` and `templates/skill-check-all-config.template` join the generation map, and the updater and validator templates match their consolidated shipped scripts.

## [0.6.8] - 2026-12-02

### Added

- `process/context-usage.md` - a dedicated shared procedure owning the context line and the `| Operation | Consumed | In use after |` context summary table for `context usage`, `verbose`, `diagnostic`, and every development-mode response, no operations table for `context usage` alone, session logs with per-message token usage counted as exposed counters, a one-off context usage summary that arms no mode, `~` estimates with their basis, omitted unexposed counters, and placement before the timing elements.
- `templates/context-usage.template` - the same procedure for generated astra-profile skills, registered in the template map and indexes.

### Changed

- Training mode applies adjustments in place - in the skill's own instruction documents, at the moment the need surfaces, in the same change set - in `SKILL.md`, `process/skill-development.md`, and the router and development templates.
- `docs/STYLE.md`, `templates/skill-style.template`, and `templates/collection-contract.template` - line endings stay as found, scripts pass the sequence through with `newline=""`, a writer that saves its own sequence is followed by a restore, and `git ls-files --eol` or a byte count verifies the result.
- `process/json-exchange.md` - the `Diagnostic Output` section becomes `JSON Mode Output`: the parameter document emits only in `json` or `diagnostic` mode or on an explicit JSON request, `diagnostic` is `verbose` plus the document, `verbose` alone never emits it, and validation-failure re-emission no longer names diagnostic mode.
- `process/operation-timing.md` - timing only: the context line and counters move to `process/context-usage.md`, the operations table drops its `Context` column to `| Operation | Time |`, and `verbose` never loads `process/json-exchange.md`.
- `process/skill-development.md` - development startup samples the clock first, closes its readiness report with the context line of `process/context-usage.md` and `Development startup operation took <m:ss>`, loads context usage and operation timing without JSON exchange, and a development response that never sampled its start reports the timing as not measured.
- `SKILL.md`, `process/skill-activation.md`, `process/decision-modes.md`, `process/README.md`, `README.md`, and `references/astra-conventions.md` - routing, lazy-load boundaries, and mode tables follow the split: operation timing for `verbose` and `diagnostic`, JSON exchange only for `json`, `diagnostic`, or an explicit JSON request.
- `scripts/check-skeleton.py` - the `process/json-exchange.md` skeleton expects `JSON Mode Output`, and `process/context-usage.md` joins the shared skeletons, so a member without it reports the file absent.
- `scripts/validate-skill.py`, `templates/skill-validator.template`, `templates/collection-contract.template`, `process/skill-template.md`, `references/skill-anatomy.md`, and `templates/README.md` - `process/context-usage.md` is a required shared procedure, and the collection contract names thirteen shared filenames.
- `templates/exchange-procedure.template`, `operation-timing.template`, `skill-activation.template`, `skill-router.template`, `decision-modes.template`, and `skill-development.template` - generated skills carry the same JSON-mode, timing, and context-usage contract.
- `evals/evals.json` - verbose emits no parameter document, diagnostic and `json` mode emit it, development startup closes with the context line, `timing` with `context usage` prints the summary table beside the operations table, `context usage` alone prints no operations table, and the operations table carries no `Context` column.

## [0.6.6] - 2026-12-01

### Added

- `process/knowledge-transfer.md` - a standalone member operation for transferring durable external knowledge into Forge through provenance capture, inventory-first selective extraction, authoritative verification, adopt, adapt, reject, or defer reconciliation, approval-gated writes to owning files, validation, and grouped reporting.
- `templates/knowledge-transfer.template` - the concise generic member procedure propagated to future astra-profile generated skills, with generated routing, catalog, activation, README, eval, validator, registry, and renderer-test coverage.
- Eval coverage for routing a knowledge-transfer request and for distinguishing it from generating a new skill.

### Changed

- The astra member contract, generated-skill anatomy, skeleton checker, structural validator, collection member-contract template, and generation guidance now include the shared knowledge-transfer surface, and the generated validator template now matches the repository validator's existing skill-update requirement.

## [0.6.5] - 2026-11-29

### Added

- The `references/evaluation-design.md` gains generated-output verification guidance for typed claims, citation applicability and freshness, recorded sanitizer chains, bounded regeneration loops, and versioned sanitized external-tool fixtures.
- The `process/parallel-execution.md` strengthens delegated work with structured worker envelopes, deterministic collection failures, malformed-item abstention, narrowed evidence scope, and negative transparency for skipped or dropped assignments.
- The `references/skill-hygiene.md` adds integrity finding classes for mutable remote instructions, compiled corpora masquerading as entry files, unpinned tool-version claims, mutating probes, and overweight test trees.
- The `references/skill-anatomy.md` records the test/runtime separation layout decision, deterministic machine-readable output, and schema-versioned consumed shapes.
- The generated member templates propagate the strengthened parallel-worker contract, and the review-procedure template uses the shared `Relation To Maintenance` skeleton heading.

## [0.6.4] - 2026-11-29

### Changed

- The `SKILL.md` router compresses the duplicated interaction-mode summary into a pointer to `process/decision-modes.md`, keeping the action-gate boundary visible at intake.
- The `process/skill-activation.md` states the exact lazy-loading boundary: the update file only when triggered, timing exchange for timing modes, JSON exchange for verbose or diagnostic modes, and no bulk document or target reads during activation.
- Instruction documents move to unwrapped logical prose lines with blank-line paragraph separation, while tables remain aligned by source width.

## [0.6.3] - 2026-11-28

### Added

- `scripts/trace-intake.py` - a Devin host profile covering the documented always-on rule files, `.devin` and `.windsurf` global-rule precedence, recursive rule discovery, trigger activation, imported Cursor rules, project skill locations, recursive third-party skill discovery, and `AI_AGENT=devin_<version>_agent` self-detection.
- Ambient intake entries now carry activation evidence, immediate cost, and deferred full-body cost for conditional, manual, and model-decision rules, and the HTML report shows that evidence in the ambient-file table.
- The `references/intake-analysis.md` records the Devin and Cursor evidence rules, the project-local scope boundary, the authoritative source set, and the token-estimation caveats checked on 2026-11-28.
- The `tests/test_trace_intake.py` covers Devin self-detection, recursive rule and skill discovery, trigger activation classes, Cursor `.mdc` recognition, and the seven-host `all` scope.
- The `tests/test_check_references.py` covers the reference checker's live-rule scope and its template/history exclusions.
- The `process/skill-maintenance.md` records the dirty-worktree boundary check before maintenance edits.

### Changed

- Cursor intake follows the vendor rule matrix: only `.mdc` rule files are project rules, description-only rules count their description as ambient context, and metadata-free rules are manual rather than always-on.
- The `scripts/check-references.py` excludes template payload documentation and historical changelog entries, matching its declared rule-document scope.
- The `scripts/validate-document.py` syncs to the collection canonical: continuation lines no longer flag as code-span sentence opens, inline code is stripped before the spaced-bold and dead-link checks, and the shared section skeleton converges - `Resolution Precedence`, `Autonomous Recording`, `Reporting Flags` in `process/decision-modes.md` and `Relation To Maintenance` in `process/session-review.md`.
- The changelog bullet style leads with a word - artifact-first openers across the file are reworded and rewrapped at the 100-character width.
- The `scripts/trace-intake.py` treats skill-route rows as routing rows for `--draw routing`, keeps path-scoped rules conditional even when they carry descriptions, and leaves user-global Devin rules outside the project-local trace.

### Fixed

- The `scripts/trace-intake.py` writes reports through the Python-compatible `Path.write_text` call instead of the unsupported `newline` keyword.

## [0.6.2] - 2026-11-28

### Added

- `process/intake-analysis.md`, `scripts/trace-intake.py`, and `references/intake-analysis.md` - a read-only intake analysis for any skill, collection, project, or folder of projects: ambient files per host, the operation catalog from routing tables, required and conditional read paths, offline token ranges, findings, and text, JSON, Markdown, or HTML output.
- The `templates/intake-report.template` and `templates/intake-report-arc42.template` - the default dashboard report (KPI tiles, phase table, composition bars, severity-labelled findings with savings, collapsible detail) and the twelve-section arc42 report, both drawing uniform inline-SVG diagrams of at most five groups of ten blocks - uniform block size and gaps, rounded corners, pastel role colours - registered as the `report` set.
- `scripts/trace-intake.py` - host scopes `self` (default), `minimal`, and `all`, an About section naming the generating agent and model with the method, checks, and authoritative sources, and Markdown output that passes Panther's document battery.

### Changed

- `scripts/format-table.py` - a table holding a pipe inside a code span is left unchanged with a warning instead of gaining a phantom column, matching the panther member's formatter.
- `process/operation-timing.md` - synced to the shared text: `timing` and `context usage` are closing-report modes that never load `process/json-exchange.md`, an armed `context usage` adds a context line above the operations table, and a mode named without a task stays armed for the session.
- `process/json-exchange.md` - the timing, context-usage, and informational modes never trigger the parameter-document emission.
- `SKILL.md` - timing and context usage route to `process/operation-timing.md` alone, and verbose or diagnostic add JSON exchange.
- `process/skill-activation.md` - slimmed to about 3,000 bytes with each rule stated once, and pending questions ask through the host's question tool.
- `README.md` - the working-modes table separates timing from diagnostic.
- `evals/evals.json` - a regression prompt for timing without JSON exchange.
- `templates/operation-timing.template`, `skill-router.template`, `decision-modes.template`, and `skill-activation.template` - generated skills route timing and context usage to the operation timing report without JSON exchange.

## [0.6.1] - 2026-11-28

### Added

- The `process/skill-update.md` and `templates/skill-update.template` - the once-per-session update check moves out of the entry point into its own shared procedure, and the router keeps a one-line Task Entry trigger.

### Changed

- `scripts/validate-skill.py` - eval issues name the eval `id` beside the list position when the two differ, so a reported eval is found by its id.
- `scripts/validate-skill.py` - a `--profile spec` run on a tree carrying the astra member markers closes with a profile-mismatch advisory, since the spec profile checks exported spec-layout skills and reports astra-schema evals as failures.
- `scripts/README.md` - documents the advisory and the eval naming.
- `tests/test_validate_skill.py` - coverage for the id naming and the mismatch advisory.
- `evals/evals.json` - a regression prompt for the profile-mismatch reading.
- `process/json-exchange.md` - a key without a value is omitted, never emitted empty or as a placeholder, and `answer` stays the one empty reply slot right after `question`.
- `process/operation-timing.md` - closing tables and the timing paragraph are separated by exactly one blank line, like paragraphs.
- `README.md` - notes that the skill is agent-neutral and works with Claude, Codex, Antigravity, Devin, and other agents that load skills.
- `scripts/validate-skill.py`, `scripts/check-skeleton.py`, `templates/map.json`, `templates/README.md`, `templates/skill-router.template`, `templates/skill-activation.template` - register the new shared procedure and its skeleton.
- `scripts/audit-skill.py` - the load profile recognizes French and Spanish Contents headings, so localized maps no longer report as missing.
- `references/optimization-patterns.md`, `references/astra-conventions.md` - a Contents table is allowed from 100 lines, matching the Anthropic authoring guidance, and required above 300.

## [0.6.0] - 2026-11-27

### Added

- `scripts/check-skeleton.py` - verifies each member's shared process files carry the required section names in order, reporting absent files, missing sections, renamed sections (close matches), and out-of-order sections - `--members` sweeps a collection.
- `scripts/sync-shared.py` - reports drift of a named shared file across member checkouts (`identical`, `differs +n/-m`, `absent`), elects a canonical copy or takes `--canonical <member>`, and `--sync` writes the canonical bytes to differing and absent copies.
- `scripts/check-references.py` - vendored shared battery tool verifying relative file references in rule documents resolve.
- `tests/test_check_skeleton.py`, `tests/test_sync_shared.py` - unit coverage.
- `SKILL.md`, `process/operation-catalog.md` - a shared-file sync operation row under the Govern family.

### Changed

- `scripts/validate-document.py` - synced to the canonical shared battery: adds the sentence-opens-with-code-span, spaced-bold-marker, and dead-link-target checks, and the spaced-bold check matches space-padded double-asterisk literals only, so correctly closed `**Label:**` headers no longer flag.
- `AGENTS.md` - the validation suite gains `check-references.py` and `check-contents.py`.
- `scripts/README.md` - tool, exit-status, footnote, and boundary lines for the new tools.

### Fixed

- `CHANGELOG.md` - the `retired;` semicolon in the 0.5.8 entry becomes a period.

## [0.5.9] - 2026-11-27

### Added

- The `README.md` gains a Use Cases table, an Advanced Examples block, a Working Modes section documenting the interaction matrix - interactive, autonomous, fully autonomous, verbose, diagnostic, informational, the timing opt-out, and the gated-action boundary - and a closing Credits section.

## [0.5.8] - 2026-11-26

### Changed

- Adopt the separate-blockquote-block convention across the repository and the generated-skill templates - a `>`-only separator row inside a quote is retired.
  Standalone rows such as `**Scope:**` and `**Key items:**` open a new blockquote block after a real blank line.
- Record the armed-mode formatting rule in `process/skill-development.md` - wrapping is a confirmed feature, never introduced on an unwrapped document without an explicit request or a declared style rule, and mechanical repairs run through document tooling.

## [0.5.7] - 2026-11-24

### Changed

- Gate the skill update check on `improvement`, `development`, and `training` working modes or explicit update requests - a plain bare activation now uses the installed package, and the generated skill and collection templates carry the same trigger.

## [0.5.6] - 2026-11-23

### Changed

- Rename the shared operations-catalog procedure file to `process/operation-catalog.md` and update every reference, index, template mapping, validator contract, and evaluator expectation.

## [0.5.5] - 2026-11-23

### Fixed

- Render `operations-catalog.template` in the `single` set - the router's Task Entry linked the file but the set never emitted it, leaving a dangling reference in every generated skill.
- Separate the catalog's `{{operations-catalog-table}}` placeholder from `{{operations-table}}` - the canonical `Operation | Family | What it covers` schema differs from the router's `Request | Route` rows, and one value could not serve both.
- Normalize table-typed context values at render: a supplied `| header |` + `|---|` block is stripped when the template slot already carries its own header, so a full-table context never doubles a header.

### Changed

- Document the table placeholder contract in `templates/README.md` and the domain-named-directory mapping (`workflows/`/`scouts/`/`tests/` onto `process/`, `evals/`, `tests/`) in `references/skill-anatomy.md`.

## [0.5.4] - 2026-11-22

### Changed

- Reorder the operations-catalog table to `Operation | Family | What it covers` per the updated shared semantics, matching the member contract.

## [0.5.3] - 2026-11-22

### Added

- Add the `training` working mode to the shared conventions and router template, and arm it across this skill's development, review, routing, and evaluation surfaces.

## [0.5.2] - 2026-11-22

### Changed

- Assess skill and collection routing, lazy loading, and standalone use with route traces and host-specific replay criteria.
- Report missing and unregistered collection members and measure index and member packages separately.
- Validate managed layout variants by their package structure and generate routers with deferred member loading.
- Preserve once-per-session startup checks and reuse results from coordinated collection updates.

## [0.5.1] - 2026-11-21

### Added

- `references/template-standards.md` - the template-standard support pattern for generated skills:
  the five owned properties, the role-based registration convention, the detection signature, the conversion hooks, and the add-a-standard checklist.
- `references/optimization-patterns.md` - nine context-economy finding classes from the best-practices intake (`description-routing-gap`, `index-row-no-trigger`, `deep-load-chain`, `load-set-gap`, `exclusive-corpus-merge`, `script-read-missignal`, `known-concept-exposition`, and the ledger-gated `hot-resource` / `cold-resource` pair), the run-read signaling and corpus-domain split restructure patterns, the differentiated resource-file section-map threshold, and the load-set re-resolution verification rule.
- `scripts/audit-skill.py` - the `--load-profile` `section_maps` surface reports each long Markdown file's map state (`contents`, `load-note`, `contents+load-note`, or `none`), the mechanical `missing-section-map` signal.
- `references/skill-hygiene.md` - the `suite-coverage-gap` gap class, the phantom-cross-reference caveat, the shared-contract sibling-pointer convention note, the convention-matched load-note/section-map insertion apply gate, and the in-repo-precedent mechanical-confidence signal.
- `references/optimization-patterns.md` - the `vendored-drift` report-only caveat and the collection shared-skeleton out-of-apply-scope rule.
- `evals/evals.json` - eval 371 locks the collection-scope, vendored-drift, name-only-map, and baseline-diff expectations.

### Changed

- `references/README.md` - the index row for the new reference with its phase-2 load trigger.
- `references/skill-anatomy.md` - a conditional pointer loads the reference when phase-2 evidence carries published-standard documents.
- `process/skill-optimization.md` - the measure stage records estimated tokens, derives per-route load sets, gates the telemetry classes on ledger load evidence, and reads the `section_maps` signal, the apply stage leaves verbatim-vendored files unpatchable, the verify stage re-resolves load sets and unmediated hops and attributes battery findings only after a pre-edit baseline diff, and collection targets pre-mark shared-skeleton files out of apply scope.
- `references/skill-hygiene.md` - the metadata-tier budget line is distinguished from the ~600-character description-diet ceiling, with the 600-700 corridor still exceeding the tier.
- `references/optimization-patterns.md` - `index-row-no-trigger` resolves the target's own registration contract before classifying, and the description diet keeps the when-not leg through compression.
- `scripts/check-contents.py` - name-only Contents maps report a NOTE and skip verification and `--fix`, and only tables declaring a numeric line column drift-check.
- `scripts/README.md`, `tests/test_audit_skill.py` - tool-contract documentation and section-map test coverage.

## [0.4.7] - 2026-11-14

### Added

- `references/skill-hygiene.md` - the role-directory placeholder consistency class:
  prescriptive-hardcode and missing-token-vocabulary detection, sanctioned false-positive shapes, vocabulary-following repair shapes, and a human-approval apply gate.
- `process/skill-housekeeping.md` - the placeholder-consistency audit check.
- `evals/evals.json` - eval 369 locks the placeholder-consistency finding and its exclusions.

### Changed

- `SKILL.md` - the audit operations row names placeholder consistency.
- `CHANGELOG.md` - the `[0.4.6]` entry is anchored retroactively, the 0.4.6 set shipped without it.

## [0.4.6] - 2026-11-13

### Added

- `SKILL.md` - a shared task-entry router table and the explicit upstream update check.
- Operation reviews across `process/forge-workflow.md`, `process/skill-housekeeping.md`, `process/skill-healing.md`, and `process/skill-optimization.md` - staged-route verification covering route prerequisites, conditional reads, and deferred context.
- `evals/evals.json` - regression evals for the staged-route reviews.

### Changed

- `process/operations-catalog.md`, `process/development.md`, `process/skill-activation.md`, `process/operation-timing.md`, `process/research-synthesis.md`, `references/astra-conventions.md`, `references/evaluation-design.md`, `references/instruction-patterns.md` - alignment with the router and review contracts.

## [0.4.5] - 2026-11-11

### Added

- `scripts/compact-evals.py` - read-only reporter of evals.json compaction candidates:
  duplicate and similar prompts, repeated and shared checks, and a savings estimate.
- `references/optimization-patterns.md` - evals.json as a measured load surface, five evals finding classes, the evals-compaction restructure pattern, and the coverage-set verification rule.
- `process/skill-optimization.md` - single-surface scope directives, an evals-scoped run measured by `compact-evals.py` instead of the load profile.
- `references/skill-hygiene.md` - an evals-suite-compaction apply gate (human approval always).
- `tests/test_compact_evals.py` - unit coverage including failing fixtures.
- `evals/evals.json` - evals 364 and 365 lock the scoped run and the schema-preserving rewrite.

### Changed

- `evals/evals.json` - compacted per the new pattern: prompt-duplicate entries merged (355 into 1, 20 into 19, 350 into 27), one style-drifting expectation normalized, every behavioral surface retained.
- `references/optimization-patterns.md`, `evals/evals.json` - session-review refinements:
  merge unions cover expected-output facets, the rewrite preserves the file's own JSON indent convention, `est_savings_bytes` is documented as an upper bound, and eval 364 locks the plan-stage ask surface.
- Rule-file Purpose blocks - blank `>` lines normalized between blockquote rows across the corpus.
- `SKILL.md`, `scripts/README.md`, `process/README.md`, `evals/README.md` - registration and coverage lines for the new capability.
- `AGENTS.md`, `docs/CONTRIBUTING.md` - the commit-message convention now records the full shape rules: repository-convention matching from `git log`, no type prefixes, no trailing period on a single-line subject, no AI attribution or trailers, and no trailing newline, with a blank line reserved for separating a subject from a real body paragraph.

## [0.4.4] - 2026-11-11

### Added

- `process/decision-modes.md` - question delivery through the host's own mechanism, with recommendation and verbose-mode guidance for prose-appended questions.
- `references/interaction-contract.md` - delivery-channel detection and repair guidance.
- `process/json-exchange.md` - question prompts stay live beside the emitted document.
- `process/skill-healing.md`, `references/skill-hygiene.md`, `AGENTS.md`, `evals/evals.json` - healing tags, JSON parity, and regression evals.

## [0.4.3] - 2026-11-11

### Added

- `references/interaction-contract.md` - the question-surface contract for skill projects:
  menu shape, paging, cancel class, multi-answer exclusivity, proceed variant, resume, and JSON parity, plus detection classes and per-layout repair shapes.
- `references/skill-hygiene.md` - a missing-interaction-contract gap class and its apply gate.
- `process/skill-housekeeping.md` - the audit stage loads the interaction-contract reference for question-surface findings.
- `evals/evals.json` - eval 360 locks the detection and repair behavior.

## [0.4.2] - 2026-11-10

### Changed

- `process/operation-timing.md` - the context-usage surface is pinned to the compact operations table with no report headings - a fuller context-usage report emits only when context usage is specifically requested, and a counter the environment does not expose is omitted entirely, never reported as `unknown` or another placeholder.

## [0.3.9] - 2026-11-08

### Fixed

- `scripts/check-update.py` - the fetch no longer overrides the repository's configured `core.sshCommand` with a blanket `GIT_SSH_COMMAND` default, which discarded the pinned credential and produced intermittent `FETCH-FAILED` verdicts under the wrong identity.
  The script now resolves `core.sshCommand` and appends `BatchMode` to OpenSSH commands.

### Changed

- `process/development.md`, `process/session-review.md` - naming `improvement` as a mode on a work request arms continuous improvement during the work itself, never the session-history gather, which still runs only on the named `improve` operation.

## [0.3.7] - 2026-11-08

### Changed

- `process/operation-timing.md` - verbose, diagnostic, and timing reports now close with an operations table carrying `Operation`, `Time`, and `Context` columns, and the driving agent and model are named once per session or on request in a separate paragraph.

## [0.3.1] - 2026-11-05

### Changed

- `scripts/audit-skill.py` - `RESOURCE_DIRS` now covers member taxonomy directories (`types/`, `languages/`, `translations/`, `scopes/`, `conventions/`, `principles/`, `sections/`, `orchestrations/`, `practices/`, `assessment/`, `synthesis`, `agents/`), so `--load-profile` index detection and reference classification no longer miss them.
  New tests cover a taxonomy index and a taxonomy broken reference.
- `references/optimization-patterns.md` - the Index-per-directory pattern now records that a target registering in its router plus a directory tree needs no per-directory index.

### Fixed

- Removed sibling-name residue from `process/self-healing.md`, `docs/MAINTENANCE.md`, and `references/skill-anatomy.md` - member files name capabilities generically, never a sibling member.
- Registered `process/self-healing.md`, `process/parallel-execution.md`, and `process/development.md` in the `process/` index - all three were routed in `SKILL.md` but missing from the directory index.

## [0.3.0] - 2026-11-05

### Added

- `process/skill-optimization.md` - the context-diet operation for a named external skill: intake, mechanical measurement, diagnosis, dry-run plan, archive-first apply, verify, byte-delta report.
- `references/optimization-patterns.md` - the evidence layer: load-surface model, eight finding classes, restructure patterns, per-layout variants, verification contract.
- `scripts/audit-skill.py --load-profile` - per-surface load metrics:
  `description_chars`, `skill_md_bytes` / `skill_md_lines`, a section line per `## ` heading, `dir_bytes` totals, and directory index presence.

### Changed

- Slimmed `SKILL.md` for progressive disclosure:
  the per-file resource catalogs moved out of the router into a Resource Map pointing at each directory's `README.md` index, the line-numbered Contents table dropped, Trigger Keywords compressed to families, and the frontmatter description tightened.
- The registration contract now registers resources in the owning directory's `README.md` index - the Operations table keeps routed procedures - applied across `AGENTS.md`, `docs/MAINTENANCE.md`, `process/skill-maintenance.md`, `process/housekeeping.md`, `process/skill-template.md`, `references/astra-conventions.md`, and the generation templates.
- The `templates/skill-router.template` emits the slim router shape - every generated skill inherits the lazy-load contract. The `process-listings` placeholder became `resource-rows` for the Resource Map's domain rows.
- The `references/README.md` records section-level loading for large references.

### Fixed

- The `templates/map.json` carried a stray `templates/parallel-execution.template` key that resolved to no file and duplicated the `parallel-execution` output path - every render and the self-test failed on it.

## [0.2.9] - 2026-10-30

### Changed

- Harmonized shared procedure surfaces with the collection member contract:
  default-armed operation timing with opt-out, JSON exchange superset envelope with `when` / `open` keys and `response` -wrapper returns, and the interaction modes documentation.
- Added `process/parallel-execution.md`, `process/housekeeping.md`, `process/self-healing.md`, and `process/development.md` shared surfaces.
- Removed sibling-skill references per member independence - validation now describes the editorial battery capability generically.
- The `references/astra-conventions.md` updated to the ten-file shared contract, the superset JSON envelope, default-armed timing, and member independence.
- The `references/skill-hygiene.md` adds shared-surface drift and sibling-reference finding classes.
  Templates regenerated to the unified texts plus four new shared-surface templates.

## [0.2.6] - 2026-10-26

### Added

- The `references/skill-hygiene.md` records the recorded-variance class:
  member divergence from the shared contract classifies `FALSE_POSITIVE` when recorded in the member's own docs or a resolved collection contract, with the sanctioned-shape enumeration and member-docs-first resolution order.

## [0.2.5] - 2026-10-26

### Added

- `process/operations-catalog.md` - the shared operations-catalog procedure:
  the canonical `Family | Operation | What it covers` table for "list all operations" requests, registered in `SKILL.md`, `process/README.md`, and `evals/evals.json`.
- `templates/operations-catalog.template` - generated skills ship the catalog file, wired through `templates/README.md`, `process/skill-template.md`, the skill-router, collection-contract, skill-validator, and skill-evaluation templates.
- `references/skill-anatomy.md`, `references/astra-conventions.md`, `references/instruction-patterns.md`, `references/trigger-design.md`, and `process/forge-workflow.md` record the operations surface as a required recommendation for generated skills.
- The `references/skill-hygiene.md` adds the missing-operations-surface gap class and `scripts/audit-skill.py` reports `operations_surface` mechanically, so a housekeeping audit flags a skill that does not clearly state its supported operations.

## [0.2.4] - 2026-10-24

### Fixed

- The `scripts/validate-skill.py` and `scripts/audit-skill.py` classify the three recurring false-positive reference shapes instead of reporting them as findings:
  `work/…` root references surface as workspace advisories, root references whose first segment exists nowhere in the tree surface as external-root advisories or notes, and only references into an existing tree stay failures.
- The `scripts/audit-skill.py` counts a file as referenced when its leading `<word>-<number>` identifier appears in the corpus, so convention-addressed archive records like `docs/changes/change-042-slug.md` no longer surface as orphans.
- The `references/skill-hygiene.md` documents the mechanical false-positive classes and `process/skill-housekeeping.md` records that they surface as notes or advisories rather than findings.

## [0.2.3] - 2026-10-23

### Fixed

- The `references/skill-hygiene.md` refines the multi-maintenance defect signal:
  a prose bound deliberately mirrored by a checking script that is constrained by tests is a sanctioned parity classified `FALSE_POSITIVE`, and the signal fires only on unguarded hand synchronization.
- The `references/skill-hygiene.md` adds the workspace-reference classification:
  an instruction directing artifacts into the gitignored `work/` tree states the convention itself, only a shipped file that depends on workspace content is a defect.
- The `references/skill-hygiene.md` exempts contract-mandated pairings from the multi-maintenance signal: "keep in sync" instructions a registration rule requires, and their echoes in scope files that teach the convention, classify `FALSE_POSITIVE`.
- The `references/skill-hygiene.md` records two dedup exemptions:
  a documented deprecation marker makes a file a sanctioned compatibility twin, and tools with documented distinct scopes are not overlap.

## [0.2.2] - 2026-10-23

### Fixed

- The `process/skill-housekeeping.md` narrows the this-repository exclusion:
  a request that names the housekeeping operation explicitly runs it on this repository under its own governing documents, while bare maintenance phrasing still resolves to maintenance mode.
- The `references/skill-hygiene.md` sharpens the audit taxonomy from the first dogfood run - hashing separates exact duplicates from divergent copies and stale-twin versus name-collision is a semantic call, a file counts as pointed to when its relative path or stem appears in the union of the skill's Markdown files, and a byte-identical restore target is not a conflict.
- The `docs/MAINTENANCE.md` records the `format-table.py` pre-step for change sets that edit tables, ahead of the editorial battery.
- The `evals/evals.json` gains a regression prompt covering the explicitly named housekeeping operation on this repository.

## [0.2.1] - 2026-10-23

### Fixed

- The `tests/` gains its `README.md` index - every distinct directory now carries one, per the member contract's directory rule.
- The `SKILL.md` registers the `process/README.md` and `tests/README.md` indexes - `process/` was the only indexed directory whose index lacked a bullet.
- The `AGENTS.md` refreshes the stale purpose sentence - it now names lifecycle management alongside creation and collection generation.
- The `SKILL.md` aligns its `process/` Contents cell with the owning role text in `docs/MAINTENANCE.md`, and the Operations table and persona prose are tightened - shorter route cells, trimmed restatements - pulling the body back toward the ~5,000-token budget.

## [0.2.0] - 2026-10-23

### Added

- `process/skill-housekeeping.md` - the governed housekeeping loop for an existing skill project or collection: intake, multi-root inventory through `scripts/audit-skill.py --discover`, mechanical and semantic audit passes, a dry-run plan, confidence-gated apply with archive-first mutation, and a closing audit log.
  Collection targets gain index-level checks, and submodule member findings are delegated as proposals to the member repositories rather than patched inside the collection checkout.
- `process/skill-healing.md` - the evidence-gated repair loop for a named external skill: evaluate, minimal candidate patches, replay against an external verifier, and promote with the target's own version and changelog rules - reflection alone never promotes, and autonomous skill auto-creation stays rejected by default.
- `references/skill-hygiene.md` - the audit taxonomy both procedures cite:
  behavioral preservation, lifecycle states, drift and contradiction classes, the single-owner map, three deduplication passes, the confidence matrix and apply gates, token budgets, and safety rules.
- `references/platform-paths.md` - the multi-root inventory contract:
  platform skill and rule roots, per-platform discovery semantics, precedence order, and portability rules.
- `scripts/audit-skill.py` - read-only inventory of skills and collections:
  layout detection, lifecycle state, package hashing, broken references, orphan detection, token estimates, and cross-root duplicate and collision reporting.
- `scripts/archive-skill.py` - staged-write archiver: snapshot, list, and conflict-preserving restore, dry-run until `--apply`, never deletes.
- The `tests/test_audit_skill.py` and `tests/test_archive_skill.py` covering both tools, including dry-run writes-nothing and restore conflict preservation.
- The `evals/evals.json` gains housekeeping, collection housekeeping, healing, mode-resolution, and multi-root regression prompts.

### Fixed

- The `CHANGELOG.md` re-anchors the `0.1.9` entries:
  the change set shipped under `0.1.9` while its entries still sat under `## [Unreleased]`.

## [0.1.9] - 2026-10-23

### Added

- The `templates/operation-timing.template` rendering `process/operation-timing.md` for generated `astra` -profile skills - the elapsed-time routine armed by the verbose, informational, diagnostic, and timing request modes.
- Registration of the new template across the generation surface:
  `templates/map.json`, `templates/README.md`, `process/skill-template.md`, `references/astra-conventions.md`, `references/skill-anatomy.md`, the `skill-router` and `collection-contract` templates, and the shared-procedure lists of `scripts/validate-skill.py` and `skill-validator.template`.
- A timing-mode eval row in `templates/skill-evaluation.template` and a forge eval covering the routine's presence in generated member trees.

## [0.1.8] - 2026-10-22

### Changed

- The `process/operation-timing.md` and `process/json-exchange.md` split the shared request modes on the diagnostic surface: `verbose`, `diagnostic`, and `timing` emit the parameter document, while `informational` arms the elapsed-time report alone - no parameter document, no expanded option lists.
- The `process/skill-activation.md` acknowledges the informational flag in the enablement opening and loads `process/operation-timing.md` for it.
- The `templates/exchange-procedure.template` and `templates/skill-activation.template` carry the same split for generated skills.
- The `evals/evals.json` strengthens the informational-mode prompt with an explicit no-parameter-document expectation.
- The `SKILL.md` and `AGENTS.md` record the merge-commit-and-push contract for upstream merges:
  a real merge may end in a commit, pushing stays a separate request.

## [0.1.7] - 2026-10-22

### Changed

- The `timing` request mode joins the verbose, informational, and diagnostic names that arm `process/operation-timing.md` - `SKILL.md`, `process/README.md`, and `evals/evals.json` follow the same contract.

## [0.1.6] - 2026-10-22

### Added

- The `process/operation-timing.md` records operation timing: under a verbose, informational, or diagnostic flag a named operation's response ends with a separate paragraph reporting `<description> operation took <m:ss>` as its last sentence.
- The `evals/evals.json` gains a diagnostic-timing regression prompt.

## [0.1.4] - 2026-10-21

### Changed

- The `references/astra-conventions.md` gains a Sister Collections section - the astra profile applies as a conformance check to collections modeled on the same member contract, with the target collection's own contract winning on conflicts.
- The `SKILL.md` triggers cover member-addition and collection-adjustment requests in any collection, and the operations table gains a conformance-check row (validator plus conventions file, verdict only, no writes).
- The `evals/evals.json` adds a member-addition regression prompt.

## [0.1.3] - 2026-10-19

### Changed

- Collection generation gains a membership model resolved at intake:
  `submodule` keeps members as pinned external repositories, `tracked` renders members as tracked `skills/<name>/` directories inside the collection repository and emits no `.gitmodules`. `process/skill-template.md`, `process/forge-workflow.md`, `references/astra-conventions.md`, and `references/layout-profiles.md` record the contract.
- The `collection` template set is membership-aware through new placeholders (`membership-prose`, `membership-usage`, `membership-hint`, `membership-rule`, `membership-install`, `membership-tree`, `membership-contract`, `membership-update`, `membership-sync`) registered in `templates/README.md`.
- Member directory naming follows two-word kebab-case - the `-skill` suffix is a standalone-repository convention, not required inside a collection.
- The `evals/evals.json` adjusts the collection eval for both models and adds a tracked-membership regression prompt.
- The `templates/collection-readme.template` and `templates/decision-modes.template` drop the `text` fence tag - plain-text blocks ship untagged fences.
- The `process/skill-template.md` records the required context keys every render input carries, and `process/forge-workflow.md` adds the staged-tree editorial pass to phase 3.

## [0.1.2] - 2026-10-19

### Changed

- The `CHANGELOG.md` drops the `Unreleased` section:
  change-set entries record directly under `## [<version>] - <date>` headings opened with the set's version bump, and `docs/VERSIONING.md` and `SKILL.md` carry the new release-record rule.
  The `0.1.1` release entries are re-anchored to their shipped version heading.
- The `references/skill-anatomy.md` records the collection test layout:
  script tests live in `tests/` at the repository root, with subdirectory containers such as `fixtures/`.

## [0.1.1] - 2026-10-19

### Added

- Layout profiles: generation targets now include the astra member layout (default), a minimal spec-conformant package per the Agent Skills specification, and Claude Code plugin/marketplace packaging - resolved at intake and recorded in the run state.
- The `process/layout-migration.md` migrates existing skills between layouts in both directions - adopt a foreign skill into astra, export a member to a minimal spec package, or package a skill as a plugin.
- `references/layout-profiles.md`, `references/instruction-patterns.md`, and `references/evaluation-design.md` codify the profile contracts, process-driven instruction design, and evaluation/security guardrails for generated skills.
- The `references/skills-specification.md` now condenses the canonical `agentskills.io/specification` - full field table, naming limits, progressive-disclosure budgets, file-reference rules, and the `skills-ref` validator.
- New template sets `spec`, `plugin`, and `marketplace` render the minimal package and the `.claude-plugin/` manifests.
- The `scripts/validate-skill.py` gains `--profile astra|spec` - the spec profile enforces only the portable specification surface.

### Changed

- Resource names spell out full words: `references/skills-specification.md` replaces `skills-spec.md`, and templates `specification-router`, `specification-readme`, `specification-evaluation`, `skill-evaluation`, and `collection-synchronization` replace their abbreviated predecessors.
  The `spec` layout profile keeps its name - only file names changed.

### Fixed

- The `CHANGELOG.md` anchors the `## [0.1.0]` release heading:
  the initial package change set shipped under `0.1.0` while its entries still sat under `## [Unreleased]`.

## [0.1.0] - 2026-10-19

### Added

- Initial Forge skill package: five-phase skill-creation pipeline, shared member contracts (activation, JSON exchange, session review, update check), the interaction-mode matrix (interactive, autonomous, fully autonomous, verbose), source conversion through an approved local MarkItDown, single-skill and collection template sets, the read-only skill validator, the deterministic template renderer, the source converter, behavioral evals, and the test suite.
