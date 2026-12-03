# Portable Agent Profile

## Purpose

> **Scope:** Portable fallback behavior for an executing agent without a specific profile

> **Key items:** exposed capabilities, strict context evidence, identity evidence, unavailable measurements

Use this profile when the executing agent is unknown, unsupported, ambiguous, or has no specific profile.

Use capabilities exposed directly by the executing agent when their meaning and authority are clear.
Never infer the executing agent from repository files, target platforms, product names, or task wording.

## Context Evidence

Use only the two qualifying evidence classes of `process/context-usage.md` for context-in-use reporting: authoritative user-visible current-context occupancy output for the active session, or verbatim host output explicitly supplied in the active conversation with provenance binding it to the active session and capture point.
Never treat session logs, transcripts, rollouts, session stores, databases, API responses, usage objects, hidden or internal metadata, pressure signals, compaction or continuation metadata, cumulative or per-call token accounting, billing or cost figures, or token estimates as evidence. No estimate basis qualifies for this report.
When exact current occupancy evidence is absent or uncertain, omit numeric context elements and report `Context usage is unavailable on this host.` once per session, and later responses print no context element.

For agent and model identity, use trusted runtime metadata.
When identity is unresolved, omit it or report it as unset according to the owning procedure.

This profile supplies fallback behavior only.
The owning workflow keeps authority for timing, context, interaction, and permission rules.
