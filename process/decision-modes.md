# Decision Modes

## Purpose

> **Scope:** How every Forge operation resolves questions, gates, and gated actions in each interaction mode.

> **Key items:** mode selection, matrix, question delivery, resolution precedence, autonomous recording, reporting flags, permission boundary, worked examples.

This file authoritatively defines the interaction modes named in `SKILL.md`, and every operation-mode procedure resolves its question surfaces through this matrix.
The session review uses this delivery contract and its own gate resolution in `process/session-review.md`.

## Contents

| Section               | Line |
|-----------------------|------|
| Mode Selection        | 26   |
| The Matrix            | 38   |
| Resolution Precedence | 62   |
| Autonomous Recording  | 74   |
| Reporting Flags       | 86   |
| Permission Boundary   | 93   |
| Worked Examples       | 101  |

Read only the sections relevant to the task.

## Mode Selection

Classify the operation first, select the interaction mode once at intake, and carry it through the run, including resume.

- Interactive is the default.
- `non-interactive` selects reply-based decisions without host prompts. It keeps every required approval and is not autonomy.
- `autonomous`, `automatic`, `unattended`, or `automated` selects autonomous mode.
- `fully autonomous`, `no questions`, or `without asking` selects fully autonomous mode and wins over a bare "autonomous".
- The `verbose` flag modifies reporting, never authorization.
- Explicit user instructions and governing project rules outrank detected defaults.
- A bare activation with no task stays informational standby in every mode - no decision surfaces exist to resolve.

## The Matrix

| Mode                  | Routine decisions and phase checkpoints                                   | Required approval or missing input                                 | Gated action (network, install, overwrite, delete)                        |
|-----------------------|---------------------------------------------------------------------------|--------------------------------------------------------------------|---------------------------------------------------------------------------|
| Interactive (default) | Ask at every material surface the procedure names, with recommendations.  | Ask before dependent work.                                         | Seek the required permission.                                             |
| Non-interactive       | Present the decision and choices without a host prompt.                   | Await a prose or JSON reply.                                       | Present the approval and await an explicit reply.                         |
| Autonomous            | Take each evidenced recommendation and explain inline.                    | Ask only when no safe, usable default exists.                      | Seek the required permission.                                             |
| Fully autonomous      | Take each evidenced recommendation without any questions, explain inline. | Skip the blocked step and dependents, continue and report partial. | Skip the unauthorized action and dependents, continue and report partial. |

A material checkpoint is a point where the run changes what it produces - the gathering plan, the architecture design, the generation write - not every routine sub-step.

### Question Delivery

Interactive questions go through the host's question mechanism whenever it has one, even when the options also appear in a plan, report, JSON document, or verbose output. Ask directly when the host cannot deliver a prompt, reissue the pending question on request, and wait for the answer - a prompt acknowledgment is not one.
Non-interactive mode presents the pending decision, choices, and recommendation in prose or JSON and waits for the reply.
A response ending on unapplied proposals (evaluation, audit, or review findings) is a pending decision: close it by asking whether to proceed and with which part, delivered per the current mode, never as a passive offer.

A question lists at most four entries, the last a cancel-class entry (`Cancel`, or `Pause`, `Skip`, `None`, `Break`, `Stop`). A cancel-class answer means no answer: the operation pauses for the next prompt, and a later `repeat` re-asks the last question and continues.
With five or more candidates the question pages: non-final pages end with `Next`, the final page carries the cancel entry, and a page is asked only after `Next` was selected.
A `Proceed` entry may replace the cancel entry where skipping is meaningful. It accepts routine recommendations and leaves separately required approvals pending.
A selection answer mixing a no-answer entry with content entries warns and is re-asked.
A `repeat` request also reissues a pending gate, in the current mode.
Under `verbose`, also state what the question decides and the consequences of each answer.

## Resolution Precedence

Resolve each surface in this order and record which tier supplied the answer:

1. An explicit user choice.
2. The target's own rules and conventions.
3. Verified source evidence.
4. A documented Forge default.
5. Unresolved.

Never manufacture a recommendation from a missing or failed source, invent domain facts, or claim a draft skill is complete when a blocked step is essential to its validity.

## Autonomous Recording

Report every autonomous resolution inline with its surface name and supplying tier, as an answered question would be recorded, and close with a compact `Decisions:` recap.
Record every resolved or skipped decision in the run-state ledger:

- `surface` - the parameter id or checkpoint name.
- `selected` or `skipped` - the value taken, or the skip verdict.
- `evidence` or `default` - which precedence tier supplied it.
- `reason` - one line.
- `mode` - the interaction mode in effect.
- `impact` - what the choice or skip changes downstream.

## Reporting Flags

`verbose`, `diagnostic`, `json`, `timing`, `context usage`, and `informational` change what a task reports, never what it selects or which gates apply.
`verbose` adds offered options and rationale, the context evaluation of `process/context-usage.md`, and the operations table, with no parameter document. For every decision row it also gives the evidence and trade-offs behind the recommendation, why each alternative was not selected, and the impact of any skipped step.
`timing`, `context usage`, and `informational` follow `process/operation-timing.md` and `process/context-usage.md`, and any context line or summary table prints only when that evidence contract is satisfied.
Only `json`, `diagnostic` (`verbose` plus the document), or an explicit JSON request emit the `process/json-exchange.md` document.

## Permission Boundary

No mode grants network access, installation, credential use, overwrite, deletion, commit, or publication, and no mode writes a file the request did not name.
Even on a no-question run, a separately gated action requires its own approval or is skipped.
In interactive and non-interactive mode, a required approval stays pending until the user expressly selects or states a decision - a blank or omitted answer, a default, or `Proceed` leaves it pending.
A requested upstream check runs when network access is already authorized. When it is not, fully autonomous mode records a `network-check-skipped` decision instead of fetching or asking, then uses the loaded router.
An autonomous run that skips a surface or action reports partial coverage.

## Worked Examples

Inline decisions read:

```
Decisions:
- research-depth -> focused (recommended; two supplied sources cover the requested scope).
- pdf-conversion -> skipped (converter unavailable without approved network access; book-only synthesis blocked).
```

If a PDF is the only source but its converter would require an unapproved install, a fully autonomous run reports conversion skipped and generation blocked, rather than emitting an ungrounded "complete" skill.
If other independent, already readable sources exist, continue synthesizing them and label the coverage gap.

The `fully autonomous` mode means zero question surfaces, not unconditional success.
