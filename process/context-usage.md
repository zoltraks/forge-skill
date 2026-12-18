# Context Usage

## Purpose

> **Scope:** The evidence-gated context-usage report of forge-skill operations - the context line and the context summary table - printed beside the operation timing report when qualifying evidence exists.

> **Key items:** trigger, qualifying evidence, context line, context summary table, counters, placement.

This file owns how Forge reports exact current context occupancy and evidence-backed operation growth.
Elapsed time, the operations table, the breakdown table, and the timing sentence stay in `process/operation-timing.md`.
It never loads `process/json-exchange.md`.

## Contents

| Section               | Line |
|-----------------------|------|
| Trigger               | 27   |
| Qualifying Evidence   | 46   |
| Context Line          | 65   |
| Context Summary Table | 74   |
| Counters              | 95   |
| Placement             | 104  |
| What Does Not Apply   | 114  |

Read only the sections relevant to the task.

## Trigger

| Mode                      | Context line | Context summary table |
|---------------------------|--------------|-----------------------|
| `context usage`           | yes          | yes                   |
| `context usage summary`   | yes          | yes                   |
| `verbose`, `diagnostic`   | yes          | yes                   |
| development mode          | yes          | yes                   |
| `timing`, `informational` | no           | no                    |
| no mode named (default)   | no           | no                    |

A mode named on a request without a task stays armed for the session and closes every later operation. A mode named on a task request applies to that task only, remaining active through any gate or parameter replies that complete it.
A `yes` in the table arms evidence evaluation and any qualifying report elements. It never promises numeric output.
Development mode per `process/skill-development.md` arms evidence-gated context reporting for every response it produces, from the readiness report on.
The `context usage` mode alone prints no operations table. Naming `timing` as well adds the operations table beside any qualifying context elements.
A request asking for the context usage summary alone - "show context usage", "context summary" - evaluates the evidence once without arming a mode.

Context usage never rides along on a response whose request armed no such mode.

## Qualifying Evidence

Only two evidence classes qualify for user-facing context-in-use reporting:

1. Authoritative user-visible current-context occupancy output for the active session.
2. Verbatim host output explicitly supplied in the active conversation with enough provenance to bind it to the active session and its capture point.

Values visible only to the model are not user-visible.
Provenance for supplied output names the user-visible host surface or command, the verbatim value, the active-session binding, and the capture point, such as immediately before or immediately after a named operation.
When any part of that provenance is missing or uncertain, the output does not qualify.

Raw transcripts, rollouts, session stores, databases, logs, API responses, usage objects, hidden or internal runtime annotations, pressure signals, compaction notices, continuation metadata, cumulative usage, billing, cost, or token-consumption figures, per-call API usage, and token estimates never qualify.
Byte-size, file-size, response-length, and tokenizer heuristics may inform offline capacity planning only. They never produce a `Context in use` value or a growth cell.
Context occupancy of any evidence class - qualifying or not, exact or estimated - is reporting-only, and occupancy values are never used for operational control, user-visible reasoning, planning, pacing, batching, deferral, simplification, scope narrowing, quality or verification reduction, compaction decisions, or claims about remaining capacity.
The host owns context management and compaction. Neither uncertainty nor exact occupancy ever justifies narrowing, simplifying, or hastening an approved task or any part of its verification, and only explicit user-visible host state or instruction changes scope.
A context window nearing exhaustion never truncates or simplifies the work - the remainder divides into further phases or tasks, transient state materializes in the working directory, and independent portions delegate to scout subagents that read their inputs from those files, per `process/parallel-execution.md`.

When no qualifying evidence states exact current occupancy, omit every numeric context element and say `Context usage is unavailable on this host.` once per session, and later responses print no context element.

## Context Line

The context line prints only when qualifying evidence states the exact current occupancy in tokens for the active session:

`Context in use: <n>k tokens`, followed by the window share - `(<p>% of <w>k)` - when the same evidence states the window size at the same capture point.

The evidence source and capture point print adjacent to the line.
Never interpolate, derive, infer, estimate, or convert another measure into occupancy or window size. The only calculation is exact presentation arithmetic on the stated occupancy and stated window size.

## Context Summary Table

The summary table prints only for a continuous sequence of operations in which every row has qualifying snapshots immediately before and immediately after the operation.
The first row needs a pre-operation baseline. Both snapshots in every pair carry enough provenance to bind them to the active session and capture points.
A single snapshot supports the context line only, never the summary table or a growth value.
If any row in the intended sequence lacks either adjacent capture, omit the table. No blank, inferred, estimated, or placeholder cells ever print.

Never calculate across compaction, clear, rewind, resume, a session boundary, or a missing capture point. Treat compaction as discontinuity. A post-discontinuity snapshot can start a later baseline only for an operation wholly after that discontinuity.

One row per operation in the proven continuous sequence, in run order, and a closing total row:

```
| Operation | Consumed | In use after |
|-----------|---------:|-------------:|
```

- `Consumed` - the exact after-minus-before difference of the paired occupancy snapshots, as `+<n>k` or `-<n>k` tokens.
- `In use after` - the exact occupancy stated by the post-operation snapshot.

The table is the context counterpart of the operations table in `process/operation-timing.md` and prints beside it, never merged into it.

## Counters

A counter means user-visible occupancy output that already satisfies the evidence classes above. Internal accounting does not become evidence because a host records it.
Never discover, read, mine, or interpret session stores, transcripts, rollouts, databases, logs, API responses, usage objects, hidden annotations, pressure signals, compaction metadata, continuation metadata, cumulative usage, billing, cost, per-call usage, or token accounting as context evidence.

For executing-agent-specific recognition of user-visible output, follow `process/agent-common.md` and read only the selected profile. Profiles never expand the qualifying evidence classes, and uncertainty resolves as unavailable.

When exact qualifying snapshot values have already been established, a helper calculator may format the line and table arithmetic. Passing values to a helper does not make them qualify, and provenance remains the agent's contractual duty.

## Placement

The context elements that qualify print before the timing elements of `process/operation-timing.md`, each a separate block divided by exactly one blank line:

1. Context line.
2. Context summary table.

When no context line qualifies, the sentence `Context usage is unavailable on this host.` is the only context element, prints once per session in the same position, and later responses print no context element.
The timing elements - breakdown table, operations table, and the timing sentence - follow, and the timing sentence stays the last sentence of the response.

## What Does Not Apply

- No parameter document - context usage never loads `process/json-exchange.md`, and a JSON document emits only in `json` or `diagnostic` mode or on an explicit JSON request.
- No timing - elapsed time, the operations table, and the heartbeat belong to `process/operation-timing.md`.
- No offline capacity planning - byte-size, file-size, response-length, and tokenizer heuristics may serve separate offline analysis, never this report.
