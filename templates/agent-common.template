# Agent Profile Selection

## Purpose

> **Scope:** Selection of executing-agent-specific guidance for workflow mechanics

> **Key items:** trusted identity, target confusion, single-profile loading, portable fallback, evidence supremacy

Use the executing-agent identity supplied by trusted runtime metadata or explicit identification by the user.
Repository files, product names, target platforms, and task wording describe the subject of work and never identify the executing agent.

Consult an agent profile only when the active workflow needs agent-specific mechanics.
Read at most one specific profile for an operation.

| Executing agent | Profile                        |
|-----------------|--------------------------------|
| Claude Code     | [Claude Code](agent-claude.md) |
| Codex           | [Codex](agent-codex.md)        |
| Devin           | [Devin](agent-devin.md)        |

Use the [portable agent profile](agent-portable.md) when the executing agent is unknown, ambiguous, contradictory, unsupported, or has no specific profile.
A specific profile is added only when it carries verified non-portable mechanics.

## Context Evidence Supremacy

For context-in-use reporting, `process/context-usage.md` is supreme.
Profiles never expand the qualifying evidence classes, never relax provenance or adjacency requirements, and never authorize hidden, internal, cumulative, per-call, or estimated measurements as evidence.
Context occupancy of any evidence class - qualifying or not, exact or estimated - is reporting-only, and occupancy values are never used for operational control, user-visible reasoning, planning, pacing, batching, deferral, simplification, scope narrowing, quality or verification reduction, compaction decisions, or claims about remaining capacity.
Uncertainty resolves as unavailable.
