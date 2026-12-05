# Trigger Design

## Purpose

> **Scope:** Writing the routing surface of a generated skill - the description and keyword lists that decide activation

> **Key items:** inclusion scope, exclusion scope, near misses, description shape

The frontmatter `description` is the only always-visible text - it decides whether the skill loads at all.
Trigger quality is routing quality.

## Description Shape

A good description carries, in order:

1. What the skill is - one line.
2. What it does - the operation families, concretely.
3. When to use it - the trigger conditions in the user's own words.
4. When not to use it - one boundary naming the nearest requests the skill must not take.
5. Maintenance scope - the "work on <name>" boundary.

This file owns the description shape - other references cite it rather than restate it.

Aim under ~600 characters, past ~700 is an overrun finding, and 1024 is the hard limit.
Prefer specific verbs ("converts PDF books into skills") over capability adjectives ("powerful document processor").

Write the what in third person ("Creates and validates...") and the when as a routing rule ("Use when..."), never in first person ("I can...") or addressing the user ("you can...").
A "Use when..." clause reads as a routing rule, while "This skill does..." alone reads as documentation.

Describe what the user is trying to achieve, not the skill's internals - the agent matches against the user's request.

Err on the pushy side: name the contexts where the skill applies, including requests that need it without naming the domain.

The when-not boundary is required, not optional - a skill sharing vocabulary with any neighbor over-triggers without it, and the boundary describes the excluded requests, never another skill by name.

## Inclusion Criteria

Trigger phrases should match how users actually ask:

- Imperative verbs naming the operation: "create a skill", "audit this repository".
- Object nouns from the domain vocabulary found in the evidence.
- The bare-activation family: "use <name>", "work with <name>", "run <name>".
- The maintenance family: "work on <name>", "improve <name>".

Group keywords by intent in the router's Trigger Keywords section - grouped lists beat flat dumps for both readability and coverage review.

The shared query-surface triggers are fixed vocabulary - a generated skill carries "list all operations", "show all capabilities", "what operations can this skill perform", and "list everything this skill can do" verbatim when it ships `process/operation-catalog.md`.

## Exclusion Criteria

Every generated router names its near misses - requests that look similar but belong elsewhere:

- A skill that summarizes PDFs should exclude "create a skill from this PDF".
- A document-authoring skill excludes "audit this codebase".
- State exclusions where the boundary is genuinely confusable, not for every imaginable non-task.

Near-miss entries belong in `evals/evals.json` too - a regression prompt per boundary verifies the skill declines correctly.

## Evidence For Triggers

Draw trigger vocabulary from the synthesis, not invention - the terminology the sources use is what users of that domain will type.
When evidence is thin, mark trigger coverage as a gap rather than padding with guesses.

## Test Cases

Design at least: one positive prompt per operation family, one near-miss prompt per exclusion boundary, and one prompt per interaction mode the skill supports.
These land in the generated `evals/evals.json`.

Description wording is tested like code - `references/evaluation-design.md` defines the trigger-eval loop: a split query set, repeated runs, and a trigger-rate threshold.
