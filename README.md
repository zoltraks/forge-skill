# Forge Skill

Forge is an Agent Skills package that creates new Agent Skills - from scratch, from research on a topic, or from external sources such as PDF books, EPUB files, Word documents, and HTML pages - and that governs existing ones through housekeeping, optimization, and evidence-gated repair. Assessments trace skill discovery, operation routing, prerequisites, and deferred resources in standalone packages and collections.

Its default `astra` layout uses a routed `SKILL.md`, shared activation / JSON-exchange / session-review procedures, an explicit upstream check, governance documents, behavioral evals, and the dual-mode autonomy contract (interactive, autonomous, fully autonomous, verbose).

Two further layouts are supported: the `spec` profile emits a minimal package conformant to the [Agent Skills specification](https://agentskills.io/specification), and the `plugin` profile wraps a spec skill in Claude Code plugin packaging.
Existing skills migrate between layouts in both directions.
Generated packages carry evidence-bound platform install notes and a manual paired-evaluation scaffold, and plugin payloads inherit both unchanged.

This skill is not built for one specific agent, it follows the open Agent Skills format and works with Claude, Codex, Antigravity, Devin, and other agents that load skills.

## What It Does

| Operation              | What it covers                                                      |
|------------------------|---------------------------------------------------------------------|
| Create a skill         | Research a topic and generate a complete skill document set         |
| Create a spec skill    | Generate a minimal spec-conformant package for any host             |
| Package a plugin       | Wrap a skill in Claude Code plugin or marketplace packaging         |
| Create a collection    | Generate an index plus independently owned member skills            |
| Migrate a layout       | Adopt a foreign skill into astra or export a member to spec         |
| Analyze a source       | Convert and survey a PDF/book/document into an evidence report      |
| Generate from analysis | Render a skill from a recorded analysis or resumed run state        |
| Update a skill         | Propose folding a new source into an existing skill                 |
| Transfer knowledge     | Verify and adopt external knowledge into Forge's owning files       |
| Housekeep a skill      | Inventory, drift, dedup, cleanup, optimize a skill or collection    |
| Analyze agent intake   | Trace read paths and context cost for any project or skill          |
| Tune a trigger         | Replay positive and negative queries against candidate descriptions |
| Repair a skill         | Evidence-gated patch, replay, and promote for a failing skill       |
| Maintain Forge         | Changes and session reviews of this repository                      |

## Use Cases

| Situation                                             | Route                                      |
|-------------------------------------------------------|--------------------------------------------|
| Generate a skill for a new topic                      | Forge workflow, `astra` layout             |
| Emit a minimal spec-conformant skill                  | Forge workflow, `spec` profile             |
| Package a skill as a Claude Code plugin               | Forge workflow, `plugin` profile           |
| Generate a skill collection with members              | Forge workflow, collection mode            |
| Turn a PDF, book, or document into a skill            | Source conversion + forge phases 2-4       |
| Adopt a foreign skill into the astra layout           | Layout migration                           |
| Assess a skill's instructions, routing, or loading    | Project housekeeping, read-only assessment |
| Optimize a skill's context cost or compact evals      | Skill optimization                         |
| Review whether a skill description triggers correctly | Trigger tuning, dry-run first              |
| Tighten the prose of a skill's documents              | Document optimization, staged and verified |
| Price agent intake paths of a project or folder       | Intake analysis, arc42-shaped report       |
| Repair a failing skill                                | Skill healing, evidence-gated              |
| Improve Forge from a bounded external source          | Knowledge transfer                         |
| Inventory skills for drift across platform roots      | Housekeeping + the discovery scan          |

## How It Works

A creation request runs a five-phase pipeline:

1. **Initialization** - classify the operation and interaction mode, open a dated gitignored run workspace, and start the run-state ledger.
2. **Research foundation** - define the question, plan bounded gathering, extract and cite evidence, and note conflicts and gaps.
3. **Architecture design** - map the distilled knowledge onto the skill router:
   triggers, operations, resource files, and the resolved profile's compatibility matrix.
4. **Generation** - render the template set with the approved context into a scratch staging area, validate, then write the target.
5. **Finalization** - run the validation suite and deliver the summary report.

External documents convert through an approved local converter - MarkItDown when installed or previously approved - with provenance, injection screening, and extraction-quality reporting.
Raw source text stays in scratch, only derived, attributed knowledge lands in the generated skill.

## Directory Tree

```
forge-skill/
├── SKILL.md          # Runtime router - modes, update check, routes, resource map, boundaries
├── AGENTS.md         # Agent entry point for maintaining this repository
├── README.md         # This file
├── CHANGELOG.md      # Release history
├── LICENSE.md        # MIT
├── process/          # Pipeline, conversion, research, and shared contracts
├── references/       # Specifications, conventions, and methodology evidence
├── templates/        # Generation skeletons and the output-path map
├── scripts/          # Mechanical tools: validation, rendering, conversion, evaluation scaffolding
├── docs/             # Governance: STYLE, VERSIONING, MAINTENANCE, CONTRIBUTING, SECURITY
├── evals/            # Behavioral regression prompts
├── platform/         # Verified host-placement notes
└── tests/            # Deterministic unit tests and synthetic fixtures
```

## Requirements

- An agent environment with file access and Python 3.10+.
- No network access for local sources. Remote fetching, cloning, and package installation always require explicit approval - including in fully autonomous mode, which skips them instead.
- MarkItDown is optional: needed only to convert binary documents such as PDF or DOCX.
  Plain text and Markdown sources work without it.

## Usage

Activate through your agent environment's skill mechanism, then name the task:

```
use forge
forge a skill for municipal permit workflows from this handbook.pdf
create a portable spec-layout skill for release notes
package the release-notes skill as a Claude Code plugin
adopt this external skill into astra
create a skill collection for our support tooling, autonomously
analyze this EPUB for a new skill, verbose
generate the skill from the recorded analysis
housekeep the permit-skill project
check my skills across platform roots for drift
repair the release-notes skill, its trigger misfires
transfer knowledge from this Agent Skills guide into forge-skill
```

Every operation accepts `autonomous`, `fully autonomous`, and `verbose` flags - see `process/decision-modes.md` for the authoritative matrix.

## Advanced Examples

```
adopt this external skill into the astra layout, keeping its own procedures
turn the captured research into a skill collection with three members
compact the permit-skill evals and cut its context cost in half
repair the release-notes skill - its trigger misfires, fully autonomous
inventory the skills across my platform roots and report drift, verbose
update the routing skill with this new source, proposal only
```

## Working Modes

Every operation runs in interactive mode by default: recommendations are shown and material checkpoints ask through the host's question mechanism.

| Mode                  | Request words                                        | Effect                                                                                                                                                    |
|-----------------------|------------------------------------------------------|-----------------------------------------------------------------------------------------------------------------------------------------------------------|
| Interactive (default) | -                                                    | Recommendations shown, material decisions ask                                                                                                             |
| Non-interactive       | `non-interactive`                                    | Pending decisions appear in prose or JSON and await explicit replies without host prompts                                                                 |
| Autonomous            | `autonomous`, `automatic`, `unattended`, `automated` | Evidenced recommendations apply without asking, gated actions still surface                                                                               |
| Fully autonomous      | `fully autonomous`, `no questions`, `without asking` | No question surfaces, blocked steps skip, and the result reports partial                                                                                  |
| Verbose               | `verbose`                                            | Options, evidence, trade-offs, and rejected alternatives added to decision reports, evidence-gated context report, operations table, no JSON document     |
| Diagnostic            | `diagnostic`, `debugging`                            | Same as verbose, plus the JSON parameter document on pending surfaces                                                                                     |
| JSON                  | `json`, `JSON mode`                                  | Formats pending decisions while preserving the selected interaction mode                                                                                  |
| Timing                | `timing`                                             | The operations table, never the JSON parameter document                                                                                                   |
| Context usage         | `context usage`                                      | Evidence-gated context-in-use line plus the context summary table when qualifying evidence exists, no operations table, never the JSON parameter document |
| Informational         | `informational`                                      | The elapsed-time report alone                                                                                                                             |
| Timing opt-out        | `no timing`                                          | Disarms the timing report for that request                                                                                                                |

Timing is armed by default on every operation, and a `verbose`, `diagnostic`, or `timing` request closes with an operations table.
The `context usage`, `verbose`, and `diagnostic` modes evaluate the context evidence and print any qualifying context-in-use line and context summary table, per `process/context-usage.md`.
Development mode prints any qualifying elements on every response, `context usage` alone prints no operations table, and asking for the context usage summary evaluates once and prints a table only when adjacent qualifying snapshots exist.

No interaction mode grants permission for network access, installation, overwrite, deletion, commit, or publication - each gated action still needs its own approval or is skipped per the mode rules.

Naming `development`, `improvement`, or `training` on a request runs the skill's upstream update check once per session and applies rule adjustments during the work.

Running `improve forge-skill` starts the session review - it gathers the session's lessons, reports findings for approval, and lands the approved changes in the rule corpus.

## Limitations

- Forge generates document sets, it does not invent domain expertise.
  A blocked essential phase produces a partial run, not an ungrounded skill.
- Automatic fold-in of new sources into an existing skill is deferred - the Update operation reports a proposed fold only.
- Conversion quality is best effort: scanned PDFs need a separate OCR path, and extraction loss is reported, never hidden.
- Housekeeping mutates a target only through its apply gates - dry-run first, archive before any removal, never hard-delete.
- Live model benchmarking and fully unsupervised self-improvement remain deferred - healing promotes only on external-verifier evidence.

## License

MIT - see `LICENSE.md`.

## Credits

Built by Filip Golewski.

If you use this skill in a project, a link back is appreciated but not required.
