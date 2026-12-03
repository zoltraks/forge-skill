# Devin Agent Profile

## Purpose

> **Scope:** Devin-specific executing-agent mechanics

> **Key items:** runtime identification, explicit user-visible output, unavailable default

## Identification

An `AI_AGENT` value beginning with `devin_` and ending with `_agent` is Devin runtime evidence.
Prefer trusted runtime metadata when trusted metadata and the `AI_AGENT` marker are both present.
Conflicting evidence uses the portable fallback.

## Context Evidence

Context usage is unavailable on Devin unless the active request explicitly supplies qualifying verbatim user-visible output for the active session.
The supplied output must state exact current occupancy and carry enough provenance to bind it to the active session and capture point.

Never use values visible only to the model, pressure signals, hidden or internal runtime annotations, session stores, databases, logs, transcripts, API responses, usage objects, compaction or continuation metadata, cumulative or per-call token accounting, billing or cost figures, or token estimates as evidence.
When that output is absent or uncertain, omit numeric context elements and report `Context usage is unavailable on this host.` once per session, and later responses print no context element.
