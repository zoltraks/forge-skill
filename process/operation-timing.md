# Operation Timing

## Purpose

> **Scope:** Elapsed-time reporting for operations, armed by default on every operation the skill answers.

> **Key items:** default arming, reporting modes, closing report, breakdown, heartbeat, identity

This file defines how Forge closes an operation with its time report.
Evidence-gated context reporting lives in `process/context-usage.md`, and qualifying elements print before this report.

## Trigger

Timing is armed by default on every operation the skill answers - local activation and task execution alike. Naming `no timing`, `without timing`, or an equivalent opt-out disarms it for that request only.

| Mode            | Adds to the closing report                                          |
|-----------------|---------------------------------------------------------------------|
| `timing`        | Operations table                                                    |
| `verbose`       | Operations table, full option lists and rationale                   |
| `diagnostic`    | Same as `verbose`, plus the parameter document for pending surfaces |
| `informational` | Nothing beyond the timing sentence                                  |

The `context usage` mode, and the evidence-gated context evaluation that `verbose`, `diagnostic`, and development mode arm, follow `process/context-usage.md`.

The `timing`, `context usage`, and `verbose` modes never load `process/json-exchange.md` - only `json` or `diagnostic` mode or an explicit JSON request emit the parameter document, which that file owns.

A mode named on a request without a task stays armed for the session and closes every later operation. A mode named on a task request applies to that task only, remaining active through any gate or parameter replies that complete it.
Modes are named in the request text, never resolved from environment variables.

## Timing

The default timing sentence is mandatory on every response - including one that pauses on a pending question or approval gate - even when no reporting mode is named. The `timing`, `verbose`, and `diagnostic` modes add report elements, but they do not arm the sentence itself.
Before closing, verify that the timing sentence is the final sentence after every table and code block. When no start clock was captured, close with `<description> operation timing was not measured` as the final sentence instead of inventing or reconstructing elapsed time.

The agent notes the system clock before starting the operation's work.

## Report

The timing elements print in this order, after any context elements of `process/context-usage.md`, each a separate block divided by exactly one blank line:

1. Breakdown table - operations past three minutes only, per Performance Analysis.
2. Operations table - `timing`, `verbose`, and `diagnostic` only, one row per operation the session has run - `context usage` alone prints none, per `process/context-usage.md`:

   | Operation | Time     |
   |-----------|----------|
   | `<name>`  | `<m:ss>` |

   Context consumed per operation belongs to the context summary table, never to a column here.
3. Timing sentence - `<description> operation took <m:ss>`, the last sentence of the response, where `<description>` names the operation the last request asked for.

## Performance Analysis

An operation that runs longer than three minutes closes with a breakdown table placed before the operations table and the timing sentence.

| Stage    | Elapsed  | Share  | Note                            |
|----------|----------|--------|---------------------------------|
| `<name>` | `<m:ss>` | `<n>%` | what consumed or saved the time |

Stage times come from command-reported elapsed values, recorded clock captures, or output timestamps.
When none exists, the note says so instead of guessing.

## Progress Heartbeat

While a backgrounded command runs past about a minute, the agent reports progress roughly every 60 seconds in one short line - current stage, items done of the total, and warnings seen.
A poll that finds no new output still earns a brief "still in <stage>" line.

## Agent Identity

The driving agent and model are named once per session - on the first report carrying an operations table - and again whenever a request asks for them, as a separate paragraph.
Use an explicit identification by the user or trusted runtime metadata for the executing agent and model. Report `unset` where the identity is unresolved.

## Coverage

Bare activation times readiness and the update check when it runs.
Task requests time the task work.
