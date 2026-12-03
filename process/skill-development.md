# Development Mode

## Purpose

> **Scope:** Standby-for-specification mode for developing this skill.

> **Key items:** trigger, local readiness check, readiness report, specification, boundaries.

This file is the contract for a development request aimed at forge-skill.

A development request names the mode but no change yet - the change arrives described once the mode has reported readiness.

## When This Applies

The request aims at this skill and names development - "work on forge-skill development", "develop forge-skill", "development mode", or an equivalent.

A bare `work on forge-skill` names no operation and stays the plain standby of `AGENTS.md` - development mode is the named operation, never the default reading.

## Procedure

1. Sample the host clock before any other step and keep the start time for the closing timing line.
2. Run the update check per `process/skill-update.md` - development mode is a named trigger - then use the resulting checkout.
3. Report readiness - repository state, version, and any uncommitted in-flight work the tree carries.
   Close the report with the evidence-gated context report of `process/context-usage.md` - any qualifying context line and context summary table - then a separate paragraph `Development startup operation took <m:ss>`, measured from the step 1 sample.
4. Proceed with a supplied change or wait for the specification.

## The Specification

The description the mode waits for names what to change or adjust - a rule, a procedure, a script, a type file, a registration.

The target is this repository's own files, edited under `docs/MAINTENANCE.md` and `docs/STYLE.md` through `process/skill-maintenance.md`.

Markdown formatting work under an armed mode - development, improvement, or training - follows the conventions the touched documents declare: wrapping is a confirmed feature, never introduced on an unwrapped document without an explicit request or a declared style rule, and mechanical repairs such as blockquote-block splits run through document tooling rather than repeated hand edits.

A development request may also name `improvement` - "work on forge-skill development and improvement".
The flag arms improvement mode for the described work:
improvements the work surfaces are applied to this repository's files through the member's own maintenance path, and the flag alone never routes to the session-history gather.

A development request may also name `training` - "work on forge-skill development and training".
The flag arms training mode for the described work:
adjustments the operations surface are applied on the fly to this repository's files through the member's own maintenance path, so the skill performs better, quicker, and with less context - the flag alone never routes to the session-history gather.
On the fly means in place: the adjustment lands in the skill's own instruction documents - entry file, procedure, rule, or script - at the moment the need surfaces, in the same change set as the work, never deferred to a later review.

## What Does Not Apply

- The mode never edits on assumption - standby ends at a described change, not before.
- Session review stays a separate operation - development mode delivers a described change, while "improve forge-skill" gathers lessons.
- An `improvement` flag on the request arms the working mode above - it never triggers the session-review gather on its own.
- A `training` flag on the request arms the working mode above - it never triggers the session-review gather on its own.
- Development startup loads `process/context-usage.md` for the context report and `process/operation-timing.md` for the timing line, and never loads `process/json-exchange.md` unless `json` or `diagnostic` mode is named.
- Timing follows `process/operation-timing.md` - the readiness report times the local development startup, and every later development response samples the clock when it starts and closes with the evidence-gated context report and its own `<description> operation took <m:ss>` paragraph, including a response that ends on a pending question.
  A development response that never sampled its start reports that the timing was not measured, never an estimate.
