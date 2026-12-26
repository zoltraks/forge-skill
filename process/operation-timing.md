# Operation Timing

## Purpose

> **Scope:** Elapsed-time reporting for every operation Forge answers, armed by default.

> **Key items:** arming, reporting modes, report order, breakdown, heartbeat, identity.

## Trigger

Timing is armed on every operation, local activation included. `no timing`, `without timing`, or an equivalent opt-out disarms it for that request only.

| Mode            | Adds to the closing report                                 |
|-----------------|------------------------------------------------------------|
| `timing`        | Operations table                                           |
| `verbose`       | Operations table, full option lists and rationale          |
| `diagnostic`    | `verbose` plus the parameter document for pending surfaces |
| `informational` | Nothing beyond the timing sentence                         |

Context reporting (`context usage`, `verbose`, `diagnostic`, development mode) follows `process/context-usage.md`.
`timing`, `context usage`, and `verbose` never load `process/json-exchange.md` - only `json`, `diagnostic`, or an explicit JSON request emit the parameter document.
A mode named without a task stays armed for the session. A mode named on a task applies to that task, including its gate and parameter replies.
Modes come from the request text, never from environment variables.

## Timing

Note the system clock before starting the operation.
Every response ends with the timing sentence, including one paused on a question or approval gate, after every table and code block.
With no start clock, end with `<description> operation timing was not measured` - never invent or reconstruct elapsed time.

## Report

Print in this order, after any context elements, each block separated by one blank line:

1. Breakdown table - only for operations past three minutes, per Performance Analysis.
2. Operations table - `timing`, `verbose`, and `diagnostic` only, one row per operation of the session, with no context column:

   | Operation | Time     |
   |-----------|----------|
   | `<name>`  | `<m:ss>` |

3. Timing sentence - `<description> operation took <m:ss>`, where `<description>` names the operation the last request asked for.

## Performance Analysis

| Stage    | Elapsed  | Share  | Note                            |
|----------|----------|--------|---------------------------------|
| `<name>` | `<m:ss>` | `<n>%` | what consumed or saved the time |

Stage times come from command-reported values, clock captures, or output timestamps. When none exists, the note says so.

## Progress Heartbeat

While a backgrounded command runs past about a minute, report one short line roughly every 60 seconds - stage, items done of total, warnings. A poll with no new output still gets a "still in <stage>" line.

## Agent Identity

Name the driving agent and model once per session, on the first report with an operations table and again when asked, as a separate paragraph.
Use the user's identification or trusted runtime metadata, else report `unset`.

## Coverage

Bare activation times readiness and any update check. Task requests time the task work.
