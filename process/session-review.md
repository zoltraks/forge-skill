# Session Review

## Purpose

> **Scope:** Procedure for improving the skill from the current session's history

> **Key items:** session gather, findings, approval gate, review modes, anonymization, validation

This file defines the session-review path of maintenance mode:
the agent reviews what happened in this conversation, extracts the lessons worth keeping, and lands them in the rule corpus.

Follow it when the request asks to improve this skill from this session - "improve forge-skill", "improve the skill from this session", "review the session for lessons".

Read the sections the task needs - grep the `## ` heading for `Modes` or `Procedure`.

## Modes

The review uses interactive intake by default and accepts the shared decision modes and reporting flag.

- **Non-interactive** - `non-interactive`. Present each pending review gate in prose or JSON and wait for an explicit reply without opening a host prompt.
- **Autonomous** - `autonomous`, `automatic`, or `unattended`.
  Every gate in this procedure resolves to its recommended option without waiting, and the completion report carries a `Decisions:` list naming each resolved surface and the option taken.
- **Verbose** - `verbose`. Every surface additionally reports the full option list and the rationale for the recommended choice, whether the surface was asked or auto-resolved.

The flags may stack.
Autonomous plus verbose resolves every gate and reports all options.

Autonomous mode resolves only this procedure's own gates: it never commits, and a session that yields no findings still reports and stops rather than inventing changes.

The review uses `process/decision-modes.md` for question delivery.

## Procedure

### Gather

Read the session's conversation history, across thread boundaries when a summary split occurred.

List what failed, surprised, or needed a workaround, and every assumption the session made - validated or broken.

Verify real state before recording a lesson: re-check files, rerun commands, confirm the reported behavior - no guessed findings.

### Findings

Map each durable lesson to the rule file or files it belongs in.

A lesson about the generation pipeline goes to `process/forge-workflow.md`, a lesson about gathering or synthesis goes to the matching `process/research-gathering.md` or `process/research-synthesis.md` file, a lesson about conversion goes to `process/source-conversion.md`, a lesson about the generated contract goes to `references/` or `process/skill-template.md`, a lesson about interaction modes goes to `process/decision-modes.md`, and a lesson about tool behavior goes to `scripts/`.

Drop lessons already covered by existing rules - the findings list names gaps, not repetitions.

The anonymization boundary in `AGENTS.md` applies:
findings describe the lesson with skill-owned examples, never with names or paths the session supplied.

### Approval

Report the findings and the proposed changes per rule file.

Obtain approval before editing. In interactive mode, ask through the host question mechanism when available and ask directly otherwise. In non-interactive mode, present the gate and wait for the user to reply.
Under JSON exchange the gate emits as the `session-review-approval` `choice` parameter per `process/json-exchange.md`.

The gate offers `Apply` (recommended), `Adjust`, and `Cancel`.

The `Adjust` option accepts a free-text correction to the findings or the proposal and re-presents the report.

Under autonomous mode the gate resolves to `Apply` without asking and the resolution is recorded in the decisions list, per Modes above.

### Apply

On approval, edit the named files per `docs/STYLE.md` and `docs/MAINTENANCE.md`.

Apply the registration contract when the change adds, removes, or renames a resource - `SKILL.md`, the `README.md` tree, `## Contents` tables, and `evals/evals.json` move together.

### Validate

Run the maintenance suite from `AGENTS.md` after the edits and report every check that ran, failed, or was skipped.

## What Does Not Apply

- A request naming `improvement` or `training` as a mode does not route here - the mode applies adjustments during the work itself, this procedure runs only when the `improve` operation is named, and a mode request reviews no history that precedes it.
- No generation machinery runs - pipeline phases, template rendering, and conversion do not apply to the skill's own files.
- No separate findings log is kept - findings land directly in the rule files they correct.
- The session's produced artifacts are not part of the review - the review extracts transferable rules, not a report of the work itself.

## Relation To Maintenance

This file is a path inside maintenance mode, not a mode of its own.

The `process/skill-maintenance.md` file routes to it, and the governing set read happens under that intake.
