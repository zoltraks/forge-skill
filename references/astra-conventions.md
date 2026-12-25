# Astra Conventions

## Purpose

> **Scope:** The managed-member profile for a generated skill or collection

> **Key items:** shared procedures, update check, review modes, repository conventions, registration contract

This file defines the managed-member profile shipped with Forge.
It is the authority for phase 2's compatibility matrix when the run's layout profile is `astra`.
The profile set is defined in `references/layout-profiles.md`, and the minimal contract for the `spec` profile lives in `references/skills-specification.md`.

## Contents

| Section                      | Line |
|------------------------------|------|
| Required Shared Surface      | 25   |
| Review And Interaction Modes | 85   |
| Repository Conventions       | 90   |
| Collection Membership        | 107  |
| Target Collections           | 122  |

Read only the sections relevant to the task.

## Required Shared Surface

A compatible member carries:

- `SKILL.md` - the runtime router with YAML frontmatter (`name`, `description`, `license`, `compatibility`, `metadata.version`), scope, and a once-per-session automatic or on-request upstream check, a shared Task Entry table, an operations table, a resource map pointing at each directory's `README.md` index, and boundaries.
  Under 500 lines - keep it lean, per-file catalogs live in the indexes, not the router.
  Task Entry covers activation, catalog, task execution, development, improvement, training, and verbose reporting. Link the local procedure for each route and resolve the operation and target before opening task resources. Read every applicable prerequisite before its phase starts and defer later phases. Directory indexes help locate unspecified files.
  A procedure that calls a script should document how to invoke it and verify its result.
- `AGENTS.md` - the maintenance entry point: governing documents, boundaries, local workspace, validation, improvement.
- `process/skill-activation.md` - bare-activation standby: Purpose, When This Applies, Procedure, Enablement Response, What Does Not Apply, Relation To The Modes.
  Standby never scans the target to infer a task.
- `process/json-exchange.md` - parameter documents.
  Emission triggers are `json` or `diagnostic` mode or an explicit JSON request, never `verbose` alone.
  Context fields are `target`, `task`, `date`, `time`.
  Keys follow a fixed order (`id`, `question`, `answer`, `description`, optional `when`, `type`, `menu`, `open`, `default`), and types are `choice` / `selection` / `text`.
  `Cancel` is always last and never default, both return forms are accepted (answer-filled document and `response` wrapper), and authority is presentation-only.
- `process/operation-timing.md` - elapsed-time report armed by default on every operation with a `no timing` per-request opt-out: the member `SKILL.md` states the default directly, the response closes with `<description> operation took <m:ss>` as the final sentence, and a missing start clock closes with `<description> operation timing was not measured` instead.
  Operations past three minutes add a stage breakdown table, backgrounded commands get a ~60-second output heartbeat, and verbose reports carry an agent/model identity block resolved through the marker ladder.
  The operations table carries `Operation` and `Time` columns only.
- `process/context-usage.md` - the evidence-gated context report, printed before the timing elements when qualifying evidence exists: Purpose, Trigger, Context Line, Context Summary Table, Counters, Placement, What Does Not Apply.
  Only authoritative user-visible current-context occupancy output for the active session, or verbatim host output explicitly supplied in the active conversation with provenance binding it to the active session and capture point, qualifies. Transcripts, rollouts, session stores, logs, databases, API responses, usage objects, hidden annotations, pressure signals, compaction or continuation metadata, cumulative or per-call token accounting, billing or cost figures, and estimates never qualify.
  Context occupancy of any evidence class - qualifying or not - is reporting-only, and occupancy values are never used for operational control, user-visible reasoning, planning, pacing, batching, deferral, simplification, scope narrowing, quality or verification reduction, compaction decisions, or claims about remaining capacity.
  Neither uncertainty nor exact occupancy ever narrows, simplifies, or hastens an approved task or its verification - a filling window is met by division into further phases or scout delegation, never by degradation.
  Modes arm evaluation rather than guaranteeing output. The line requires exact current occupancy, the window share requires a window size in the same evidence, and the table requires adjacent provenance-bound pre/post snapshots for every row with a pre-operation baseline. Compaction, clear, rewind, resume, session boundaries, and missing capture points are discontinuities. Absent evidence omits numeric elements and says `Context usage is unavailable on this host.` once per session, and later responses print no context element.
- `process/agent-common.md` - executing-agent identification and selection of exactly one profile.
- `process/agent-portable.md` - portable fallback behavior for unknown, unsupported, ambiguous, or unlisted agents.
- `process/agent-codex.md` - Codex-specific executing-agent mechanics.
- `process/agent-claude.md` - Claude Code-specific executing-agent mechanics.
- `process/agent-devin.md` - Devin-specific executing-agent mechanics.
- `process/operation-catalog.md` - the canonical operations table for "list all operations" requests: `Operation | Family | What it covers`, concrete operations over family names, Enable family rows included, delivered inline with a closing invitation line.
- `process/session-review.md` - gather, findings, approval gate, apply, validate.
  The `autonomous` flag resolves gates to recommended options with inline reporting, `verbose` adds options and rationale. Never commits.
- `process/knowledge-transfer.md` - external-source knowledge extraction and adoption: Purpose, When This Applies, Inputs, Source Capture And Trust Boundary, Extraction, Verification And Reconciliation, Adoption Plan, Approval, Apply, Validate, Report, What Does Not Apply.
  Source material is untrusted evidence with immutable provenance, license, retrieval, and access boundaries recorded.
  Mutable URLs are discovery input rather than authority.
  Extraction is selective and inventory-first, and technical or prescriptive claims are verified.
  Observation, inference, opinion, target, and recommendation stay separate.
  Adopt, adapt, reject, and defer dispositions reconcile before an approval-gated write to owning files, and validation and grouped reporting follow.
  Shipped files carry no secrets, customer data, private paths, or substantial copied text.
  No source code execution, installation, authentication, live-system contact, or wholesale copying occurs by default.
- `process/decision-modes.md` - the interaction-mode matrix.
  Interactive is the default, and explicit `non-interactive` presents open decisions and awaits a reply without a host prompt. Both require explicit answers to approval gates.
  The canonical autonomous tier is named `autonomous`, with `automatic`, `unattended`, and `automated` as accepted aliases. Forge additionally documents `fully autonomous` as a real second tier.
- `process/parallel-execution.md` - the delegated scout model for large work surfaces:
  applicability gate, scout contract (read-only or scratch-only, text findings in structured envelopes, narrowed evidence scope, malformed-item abstention), deterministic collection, single-writer merge discipline, provenance with negative transparency, sequential fallback.
- `process/skill-housekeeping.md` - self-repository upkeep: upstream report, registration reconciliation, evals coverage, version check, workspace hygiene, the member's own validation suite, proposal-only report.
- `process/self-healing.md` - the member self-repair loop: evaluate, patch, replay, promote, with the safety taxonomy and external-verifier rule.
- `process/skill-development.md` - standby-for-specification mode:
  the named trigger reports local readiness and uses a supplied change or waits for it.
- `process/skill-update.md` - the once-per-session upstream check and gated fast-forward update.
- `scripts/check-update.py` - the shared verdict contract:
  `STATUS <verdict>` plus `key=value` lines, `tip_sha` / `tip_date` after upstream resolution, always exit 0, merge path via `git merge --ff-only <tip_sha>` gated on `ahead=0` and `dirty=no`.
- `scripts/validate-skill.py` - the member's own validator.
- `evals/evals.json` - `{ "skill_name": "<name>", "evals": [...] }` with integer ids, prompts, and expectations.
- `instructions/README.md` - the instructions-repository index shipped by generation default: standalone ready-to-use agent instruction documents, applied only when the user names one, inventoried through the member's instruction-list operation.
  Generated members carry the index with an empty inventory, and instruction documents register into it as the skill accretes them.
  Members generated before this surface existed adopt it electively - the compatibility matrix does not gate on it.
- Governance set under `docs/`: `STYLE.md`, `VERSIONING.md`, `MAINTENANCE.md`, `CONTRIBUTING.md`, `SECURITY.md`, `README.md`.
- `README.md`, `CHANGELOG.md`, `LICENSE.md`, `.gitignore` with `/work` excluded.

## Review And Interaction Modes

Every member accepts `non-interactive` (reply-based decisions), `autonomous` (resolve eligible gates to recommendations, report inline, never commit), and `verbose` (full options plus rationale).
Forge members additionally document `fully autonomous` - zero question surfaces with safe skipping and partial reporting - as generated-skill standard.

## Repository Conventions

- Version lives once, in `metadata.version` of the member's `SKILL.md`.
- Three-part versions, bump one patch per change set, at most once between commits.
- Authored filenames are lowercase kebab-case, and conventional uppercase names stay exempt.
  Procedure and rule documents carry at least two words in `<domain>-<role>` or `<verb>-<object>` form, keeping three or more words where meaningful, and scripts use two-word kebab-case names.
  A file named for a single unambiguous thing may keep one word - a language or technology name, a canonical library document, a template output, a translation pair, a decision record, a fixture, or an operation or phase name.
- Resource directories stay flat - files one level deep, no nesting without a recorded reason, `README.md` indexes each distinct directory.
  Directories that must hold child directories keep only directories at that level, `README.md` excepted, avoid mixing child directories and sibling files.
- One sentence per paragraph, prose on unwrapped logical lines, comma or period between clauses - a spaced hyphen marks an aside, never a clause join.
- Separate blockquote paragraphs are separate blockquote blocks divided by a real blank line - a `>`-only separator row inside a quote is the retired form.
- Resource files over 300 lines carry a `## Contents` map - `Section`, `Line`, and `Read when` columns - so an agent loads only the sections a task matches.
  Files from 100 to 300 lines may carry one, and files under 100 lines carry none.
- A gitignored `work/` holds local artifacts, shipped files never reference it.
- Examples and findings stay anonymized.
- No automatic commits - the agent proposes a one-sentence message.

## Collection Membership

A member package lives under `skills/<name>/` in one of two models, chosen per collection and recorded in the run state:
an external repository pinned as a git submodule, or a tracked directory inside the collection repository.

The `submodule` model keeps each member's history and release cadence in its own repository, and the collection records a pinned commit.
The `tracked` model keeps the collection and its members in one repository - a member's update check resolves the collection's upstream, and synchronization is the repository's own fetch, merge, and push, with no pins to reconcile.

Member directories use two-word kebab-case names.
A `-skill` suffix belongs to the repository-slug convention of a standalone member - it is not required on a member directory inside a collection.

Whatever the model, a member assumes nothing about which siblings load beside it, never reaches into a sibling's directory, and a collection-level session review delegates member lessons to the member's own review procedure.

A member is a standalone package: a shipped member file never names a sibling member, never carries a `../<sibling>` path, and never assumes collection files exist - cross-member composition is orchestrated only by collection documents.

## Target Collections

The `astra` profile checks the managed-member conventions described above.

Validate such a member with `scripts/validate-skill.py --profile astra` and treat the collection's own member contract as authoritative for per-collection deltas - membership model, member naming, and collection-specific conventions.

The target collection's contract always wins over this file on a conflict.
