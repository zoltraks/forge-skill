# Context Usage

## Purpose

> **Scope:** The evidence-gated context-usage report of forge-skill operations - the context line and the context summary table - printed beside the timing report.

> **Key items:** trigger, qualifying evidence, context line, summary table, counters, placement.

## Trigger

| Mode                                         | Context line and summary table |
|----------------------------------------------|--------------------------------|
| `context usage`, `context usage summary`     | armed                          |
| `verbose`, `diagnostic`, development mode    | armed                          |
| `timing`, `informational`, no mode (default) | not armed                      |

Armed means evidence is evaluated and qualifying elements print. It never promises numbers, and an unarmed response never carries context output.
A mode named without a task stays armed for the session. A mode named on a task applies to that task, including its gate and parameter replies.
Development mode (`process/skill-development.md`) arms reporting for every response it produces, from the readiness report on.
`context usage` alone prints no operations table - adding `timing` prints it too.
"Show context usage" or "context summary" evaluates the evidence once without arming a mode.

## Qualifying Evidence

Only two evidence classes qualify for user-facing context-in-use reporting:

1. Authoritative user-visible current-context occupancy output for the active session.
2. Verbatim host output explicitly supplied in the active conversation, with provenance binding it to the active session and capture point.

Provenance names the user-visible host surface or command, the verbatim value, the session binding, and the capture point, such as immediately before or immediately after a named operation.
Missing or uncertain provenance disqualifies the output.
Values visible only to the model are not user-visible.

Never qualifying: transcripts, rollouts, session stores, databases, logs, API responses, usage objects, hidden or internal annotations, pressure signals, compaction notices, continuation metadata, cumulative or per-call token figures, billing or cost, and estimates.
Size or tokenizer heuristics serve offline capacity planning only, never a report value.

Occupancy of any evidence class, qualifying or not, exact or estimated, is reporting-only and is never used for operational control, user-visible reasoning, planning, pacing, batching, deferral, simplification, scope narrowing, quality or verification reduction, compaction decisions, or claims about remaining capacity.
Neither uncertainty nor exact occupancy ever justifies narrowing, simplifying, or hastening an approved task or any part of its verification.
The host owns context management. Only explicit user-visible host state or instructions change scope. A filling window is handled by splitting into phases, keeping transient state in the working directory, and delegating independent parts to scouts that read their inputs from those files, per `process/parallel-execution.md`, never by truncating or simplifying.

Without qualifying evidence, omit every numeric context element and say `Context usage is unavailable on this host.` once per session.

## Context Line

Printed only when qualifying evidence states the exact current occupancy in tokens:

`Context in use: <n>k tokens`, plus `(<p>% of <w>k)` when the same evidence states the window size at the same capture point.

The evidence source and capture point print beside it.
Never interpolate, derive, estimate, or convert another measure - only exact presentation arithmetic on stated values.

## Context Summary Table

Printed only for a continuous sequence of operations in which every row has qualifying snapshots immediately before and immediately after the operation, including a baseline before the first.
One snapshot supports the context line only. If any row lacks a capture, omit the whole table - never blank, estimated, or placeholder cells.
Never calculate across compaction, clear, rewind, resume, a session boundary, or a missing capture. Treat compaction as discontinuity: a later baseline serves only operations wholly after it.

One row per operation in run order, then a total row:

| Operation | Consumed | In use after |
|-----------|---------:|-------------:|

- `Consumed` - exact after-minus-before difference, as `+<n>k` or `-<n>k` tokens.
- `In use after` - occupancy stated by the post-operation snapshot.

It prints beside the operations table of `process/operation-timing.md`, never merged into it.

## Counters

A counter is user-visible occupancy output that satisfies Qualifying Evidence. A host recording internal accounting does not make it evidence - never discover, read, mine, or interpret it.
To recognize user-visible output of a specific executing agent, follow `process/agent-common.md` and read only the selected profile. Profiles never expand the evidence classes, and uncertainty resolves as unavailable.
A helper calculator may format arithmetic from already-qualified values. Passing a value to it does not qualify it, and provenance remains the agent's duty.

## Placement

Each element is a separate block: context line, then summary table, then the timing elements of `process/operation-timing.md`, with the timing sentence last.
The unavailable sentence takes the context position and later responses print no context element.

## What Does Not Apply

- No parameter document - this file never loads `process/json-exchange.md`. JSON emits only in `json` or `diagnostic` mode or on explicit request.
- No timing - elapsed time, the operations table, and the heartbeat belong to `process/operation-timing.md`.
