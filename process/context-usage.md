# Context Usage

## Purpose

> **Scope:** The context-usage report of forge-skill operations - the context line and the context summary table - printed beside the operation timing report.

> **Key items:** trigger, context line, context summary table, counters, placement.

This file owns how Forge reports the context an operation consumed and the context now in use.
Elapsed time, the operations table, the breakdown table, and the timing sentence stay in `process/operation-timing.md`.
It never loads `process/json-exchange.md`.

## Trigger

| Mode                      | Context line | Context summary table |
|---------------------------|--------------|-----------------------|
| `context usage`           | yes          | yes                   |
| `context usage summary`   | yes          | yes                   |
| `verbose`, `diagnostic`   | yes          | yes                   |
| development mode          | yes          | yes                   |
| `timing`, `informational` | no           | no                    |
| no mode named (default)   | no           | no                    |

A mode named on a request without a task stays armed for the session and closes every later operation. A mode named on a task request applies to that request only.
Development mode per `process/skill-development.md` arms the context line and the context summary table for every response it produces, from the readiness report on.
The `context usage` mode alone prints no operations table, because the summary table already carries one row per operation. Naming `timing` as well adds the operations table beside it.
A request asking for the context usage summary alone - "show context usage", "context summary" - prints the summary table once without arming a mode.

Context usage never rides along on a response whose request armed no such mode.

## Context Line

`Context in use: <n>k tokens`, followed by the window share - `(<p>% of <w>k)` - when the window size is known.

## Context Summary Table

One row per operation the session has run, in run order, and a closing total row:

```
| Operation | Consumed | In use after |
|-----------|---------:|-------------:|
```

- `Consumed` - the context the operation added, as `+<n>k` tokens or a window share.
- `In use after` - the context in use when the operation closed.

The table is the context counterpart of the operations table in `process/operation-timing.md` and prints beside it, never merged into it.

## Counters

Counters come from the host - a token counter it reports, or one it records in its own session store or logs, which counts as exposed even without a dedicated command.
A session log that records per-message token usage is such a counter.
An estimate is marked `~`, and the estimate basis - for example read file sizes and response lengths - is named once below the table.
A counter the environment does not expose and no basis can estimate is omitted entirely, never reported as `unknown` or another placeholder.
When every counter is omitted, the context elements do not print, and the response says once that context usage is unavailable on this host.

## Placement

The context elements print before the timing elements of `process/operation-timing.md`, each a separate block divided by exactly one blank line:

1. Context line.
2. Context summary table.

The timing elements - breakdown table, operations table, and the timing sentence - follow, and the timing sentence stays the last sentence of the response.

## What Does Not Apply

- No parameter document - context usage never loads `process/json-exchange.md`, and a JSON document emits only in `json` or `diagnostic` mode or on an explicit JSON request.
- No timing - elapsed time, the operations table, and the heartbeat belong to `process/operation-timing.md`.
