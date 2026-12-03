# Codex Agent Profile

## Purpose

> **Scope:** Codex-specific executing-agent mechanics

> **Key items:** explicit user-visible output, rollout prohibition, unavailable default

## Context Evidence

Only explicitly supplied verbatim user-visible Codex output values qualify for context-in-use reporting.
The supplied output must state exact current occupancy and carry enough provenance to bind it to the active session and capture point.

Never discover, select, read, or mine rollout files or session stores. Never use `CODEX_THREAD_ID` to locate evidence. Never use `token_count`, `last_token_usage`, internal metadata, logs, API responses, usage objects, hidden annotations, compaction or continuation metadata, cumulative or per-call token accounting, billing or cost figures, or token estimates as evidence.
When qualifying user-visible output is absent or uncertain, omit numeric context elements and report `Context usage is unavailable on this host.` once per session, and later responses print no context element.
