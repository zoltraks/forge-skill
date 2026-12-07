# Trigger Design

## Purpose

> **Scope:** Writing the routing surface of a generated skill - the description and keyword lists that decide activation

> **Key items:** inclusion scope, exclusion scope, near misses, description shape

The frontmatter `description` is the only always-visible text - it decides whether the skill loads at all.
Trigger quality is routing quality.

## Description Shape

A good description carries, in order:

1. The key use case - one line first, because hosts can truncate listing text.
2. The capability boundary - the operation families as outcomes, concretely and without workflow steps.
3. When to use it - the trigger conditions in the user's own words.
4. When not to use it - one boundary naming the nearest requests the skill must not take.
5. Maintenance scope - the "work on <name>" boundary.

The first two items state capability, not workflow - an agent that reads a workflow summary in the description may follow the summary instead of loading the skill.

This file owns the description shape - other references cite it rather than restate it.

Aim under ~600 characters, past ~700 is an overrun finding, and 1024 is the hard limit.
Prefer specific verbs ("converts PDF books into skills") over capability adjectives ("powerful document processor").

Write the what in third person ("Creates and validates...") and the when as a routing rule ("Use when..."), never in first person ("I can...") or addressing the user ("you can...").
A "Use when..." clause reads as a routing rule, while "This skill does..." alone reads as documentation.

Describe what the user is trying to achieve, not the skill's internals - the agent matches against the user's request.

Err on the pushy side: name the contexts where the skill applies, including requests that need it without naming the domain.
The pushy guidance means listing triggering contexts, not compressing procedure steps into the description.

The when-not boundary is required, not optional - a skill sharing vocabulary with any neighbor over-triggers without it, and the boundary describes the excluded requests, never another skill by name.

This shape was checked against [the Agent Skills description guide](https://agentskills.io/skill-creation/optimizing-descriptions.md), [the Codex build-skills documentation](https://learn.chatgpt.com/docs/build-skills.md), [the Claude Code skills documentation](https://code.claude.com/docs/en/skills.md), and [the superpowers writing-skills guidance](https://raw.githubusercontent.com/obra/superpowers/main/skills/writing-skills/SKILL.md) on 2026-12-07.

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

## Trigger Query Suite

A trigger-review run records its replay cases in a JSON query suite beside the run workspace:

```json
{
  "positive": ["a request that should trigger the skill"],
  "negative": ["a request that should not trigger the skill"]
}
```

Write eight to ten positive and eight to ten negative queries in the user's own imperative phrasing, shuffle their order before recording them, and keep each query independent of the current description wording.
`evals/trigger-queries.json` is Forge's own labeled suite, while a target skill's run suite lives in that run's workspace rather than inside the target package.
`scripts/trigger-rate.py` aggregates records written by an approved external harness: iteration, train or validation split, polarity, query, and whether the skill triggered.
It reports positive and negative rates per split and selects the best iteration by validation score.
The script never runs an agent, model, or target skill, and its aggregate is evidence for review rather than proof by itself.

## Test Cases

Design at least: one positive prompt per operation family, one near-miss prompt per exclusion boundary, and one prompt per interaction mode the skill supports.
These land in the generated `evals/evals.json`.

Description wording is tested like code - `references/evaluation-design.md` defines the trigger-eval loop: a split query set, repeated runs, and a trigger-rate threshold.
