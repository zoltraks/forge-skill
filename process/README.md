# Process Files

## Purpose

> **Scope:** Index of the procedures under `process/`

> **Key items:** load order, shared contracts, pipeline files

Load a procedure only when the task reaches it - progressive disclosure stays lazy.

## Index

| File                       | When to load                                                    |
|----------------------------|-----------------------------------------------------------------|
| `skill-activation.md`      | Bare activation - the request names the skill but no task       |
| `skill-maintenance.md`     | The request targets this repository's own files                 |
| `json-exchange.md`         | JSON or diagnostic mode, explicit JSON parameter requests       |
| `operation-timing.md`      | Operation timing under the shared mode names                    |
| `context-usage.md`         | Evidence-gated context line and context summary table           |
| `agent-common.md`          | Executing-agent profile selection                               |
| `agent-portable.md`        | Portable fallback executing-agent behavior                      |
| `agent-codex.md`           | Codex executing-agent mechanics                                 |
| `agent-claude.md`          | Claude Code executing-agent mechanics                           |
| `agent-devin.md`           | Devin executing-agent mechanics                                 |
| `operation-catalog.md`     | Full operations table for "list all operations" requests        |
| `decision-modes.md`        | Any operation run - the interaction-mode matrix                 |
| `session-review.md`        | "Improve the skill from this session" requests                  |
| `forge-workflow.md`        | Any generation operation - the five-phase pipeline              |
| `research-gathering.md`    | Phase 1 intake - brief, inventory, plan, extraction             |
| `research-synthesis.md`    | Phase 1 output - distillation into the rule map                 |
| `source-conversion.md`     | A source needs binary/markup conversion                         |
| `knowledge-transfer.md`    | External-source knowledge extraction and adoption into Forge    |
| `skill-template.md`        | Phase 2-3 - what a generated skill must contain                 |
| `layout-migration.md`      | Converting an existing skill between layout profiles            |
| `project-housekeeping.md`  | Assess or improve a skill or collection, including lazy loading |
| `skill-optimization.md`    | Optimize a named external skill's context cost or evals         |
| `document-optimization.md` | Optimize the prose of a named skill's or collection's documents |
| `intake-analysis.md`       | Trace agent intake paths and context cost of any target         |
| `skill-healing.md`         | Repair or improve a named external skill, evidence-gated        |
| `skill-housekeeping.md`    | Self-repository upkeep routine                                  |
| `self-healing.md`          | Evidence-gated repair of a named defect in this skill           |
| `parallel-execution.md`    | Large work surfaces split across read-only scouts               |
| `skill-development.md`     | "Work on forge-skill development" standby mode                  |
| `skill-update.md`          | Once-per-session upstream check and fast-forward update         |
