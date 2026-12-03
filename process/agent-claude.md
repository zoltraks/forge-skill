# Claude Code Agent Profile

## Purpose

> **Scope:** Claude Code-specific executing-agent mechanics

> **Key items:** explicit user-visible output, transcript prohibition, unavailable default

## Context Evidence

Only explicitly supplied verbatim user-visible Claude Code output values qualify for context-in-use reporting.
The supplied output must state exact current occupancy and carry enough provenance to bind it to the active session and capture point.

Never discover, read, or mine `.claude/projects` transcripts, session stores, logs, or databases. Never sum or convert `usage` object fields such as `input_tokens`, cache-input fields, or `output_tokens`. Never use API responses, hidden annotations, compaction or continuation metadata, cumulative or per-call token accounting, billing or cost figures, or token estimates as evidence.
When qualifying user-visible output is absent or uncertain, omit numeric context elements and report `Context usage is unavailable on this host.` once per session, and later responses print no context element.
