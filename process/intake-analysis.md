# Intake Analysis

## Purpose

> **Scope:** Read-only analysis of how an agent takes in a project, skill, collection, or folder of projects - what loads at session start, which operations the instructions offer, and what each operation's read path costs in context.

> **Key items:** target resolution, discovery, operation catalog, path tracing, context estimate, findings, report formats, interaction modes

This file defines the intake-analysis operation.

Follow it for requests like "analyze agent intake paths for <target>", "how much context does an agent use on <project>", "trace what an agent reads for <operation>", or "report the context cost of <skill>".

The operation applies to any directory that carries agent instructions - a skill, a collection, an application repository, or a folder holding several of them.
Its first use case is a skill project, so skill packages get the richest model.

## When This Applies

The target is a directory. A target without any instruction surface ends with that finding.

A request to reduce a named skill's context cost after the analysis routes to `process/skill-optimization.md` - this operation never mutates the target.

## Modes

The run resolves its question surfaces through `process/decision-modes.md`.

- Interactive (default) - ask the report format, the host set, and the operations to draw before rendering.
- Autonomous - Markdown, every host, and the top eight operations by worst path.
- Verbose - every finding also reports its evidence file and the estimator caveat.

## Procedure

### 1. Intake

Resolve the target directory and the host scope:

| Scope            | `--host`  | Hosts                                                     |
|------------------|-----------|-----------------------------------------------------------|
| Single (default) | `self`    | The agent running the analysis, detected                  |
| Minimal          | `minimal` | Claude Code and Codex                                     |
| All supported    | `all`     | Claude Code, Codex, Cursor, Copilot, Gemini, skills hosts |

Offer the three scopes in that order, Single recommended.
A named list such as `claude,cursor` is also accepted.
Resolve the report format: inline summary, Markdown, HTML, or both files.
Resolve the output location before rendering: inspect the target's documentation report and audit roots, versioned or dated subdirectories, existing report series, revision and language suffixes, and Markdown or HTML sibling conventions. An explicit user path wins exactly, an ambiguous target convention becomes an intake question, and the skill's scratch workspace holds drafts only.
Resolve the style: `intake` (default) or `arc42`, the operations to draw, and the window size the shares assume.
Ask through the host's question mechanism in interactive mode.

### 2. Trace

Run `python3 <skill-root>/scripts/trace-intake.py <target> --host <hosts> --format json` for the model, then the requested format with `--out <file>`.
Add `--style arc42` for the twelve-section layout, `--top <n>` and `--draw routing` to choose the drawn read paths, `--window <tokens>` for the window assumption, and `--title <name>` when the target's rules name the project.
Pass `--agent <product>` and `--model <id>` so the report names who generated it - an unknown value prints `NOT SPECIFIED`, never a guess.

The tool performs four mechanical stages:

1. Discovery - ambient files per host, `@path` imports up to four hops, rules, and skill or agent metadata, per `references/intake-analysis.md`.
2. Operation catalog - rows of routing tables whose first column names a task, request, trigger, or operation, each skill's activation, and the rows of each skill's own tables.
3. Path tracing - required reads named by the row, including `DOC#Heading` sections, headings named in the row text, and `+name` read bundles, then conditional reads those files point to up to `--depth`.
4. Pricing - an offline token estimate per file or section, with ambient, minimum, and maximum per operation.

### 3. Review

Read the model before reporting - the tool extracts, the agent judges.

- Confirm the operation list against the target's own routing - add an operation the tables miss and name it in the report as agent-added.
- Treat a conditional total as an upper bound, never as an expected cost.
- Treat zero ambient cost for a host with no fallback instructions as missing coverage, not efficiency.
- Treat duplicate skill metadata across discovery roots as a host-visible cost only after checking whether the duplication is deliberate adapter or configuration behavior.
- Check each `high` finding by opening the file it names.
- Inventory the deterministic verification control plane beside intake cost: canonical lane runner and lane selection, generated-input boundaries, locking or overlap protection, child-process cleanup, CI, hooks, permissions, protected instruction files, and executable evals. Presence is a readiness signal only, never proof of correct use.
- Flag verification instructions that prescribe a heavy default lane without a measured quick/standard split. Instruction context cost and verification runtime cost are separate findings.

### 4. Report

Deliver the requested format.

- Inline - the ambient table per host, the five heaviest operations, and the findings.
- Markdown - the arc42-shaped report the tool writes, Mermaid diagrams included.
- HTML - the same model through `templates/intake-report.template`.

Each finding the agent confirmed or rejected in Review is stated in the reply, with the estimator range: about -20% to +35% around the reported value.

## Report Shape

The default `intake` style leads with the decision data:

| Section       | Content                                                                    |
|---------------|----------------------------------------------------------------------------|
| Summary       | KPI tiles, the phase table from session start to widest path, top findings |
| Session Start | Composition bars per host on one scale, host diagram, ranked ambient files |
| Operations    | Required and conditional bars, collapsible catalog, read-path diagrams     |
| Documents     | Folder grid, hot documents, documents no route reaches                     |
| Findings      | Severity, recommendation, and per-run saving for each finding              |
| About         | Generating agent and model, summary, method, checks, authoritative sources |

Every number is marked as an estimate, severity reads from icon and text rather than colour alone, and detail sits in collapsible blocks that open for print.

The `arc42` style follows the twelve arc42 sections, mapped to intake:

| Section                  | Intake content                                         |
|--------------------------|--------------------------------------------------------|
| 1 Introduction and Goals | Target, hosts, depth, analysis goals                   |
| 2 Constraints            | Host loading limits and the estimator                  |
| 3 Context and Scope      | Ambient files by host, diagram and table               |
| 4 Solution Strategy      | Operation count, ambient cost, median required path    |
| 5 Building Block View    | Traced documents grouped by directory                  |
| 6 Runtime View           | Operation catalog, token bars, one read-path diagram   |
| 7 Deployment View        | Host support matrix                                    |
| 8 Cross-cutting Concepts | Ambient intake, imports, sections, bundles, disclosure |
| 9 Architecture Decisions | Intake choices the instructions encode                 |
| 10 Quality Requirements  | Budgets and results                                    |
| 11 Risks and Debts       | Findings by severity                                   |
| 12 Glossary              | Report terms                                           |

Diagrams stay readable: at most five groups of ten blocks, or one chain of ten steps.
A larger set splits into numbered parts, and overflow folds into a `+N more` block.
Every diagram comes from one model with fixed block size, gaps, and font.
HTML draws it as inline SVG - rounded rectangles in the manner of BPMN activities, pastel fills per role, a four-value `viewBox`, and an accessible name - with no external script.
Markdown draws the same model as a Mermaid `block-beta` diagram with rounded blocks.

Both styles close with an About section: the generating agent and model, a summary of how the simulation works, the method, what was checked, and the authoritative sources kept apart from the tool's own heuristics.

The Markdown output follows plain-text-readable conventions - a purpose line, one sentence per paragraph, tables aligned by source width, no headings below H3 - and passes the skill's own `scripts/check-document.py --split` battery.

## What Does Not Apply

- No mutation - the operation reads the target and writes only the requested report file.
- No network access - the HTML report loads Mermaid from a pinned CDN when opened, and shows each diagram's source when the CDN is unreachable.
- No tokenizer claim - every count is an estimate.
- A target's own rules govern where the report file may be written.
