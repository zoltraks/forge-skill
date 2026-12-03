# Skill Activation

## Purpose

> **Scope:** Standby procedure for a request that activates Forge without naming a task

> **Key items:** referent resolution, standby, enablement response

## When This Applies

A bare activation names the skill and no operation - "use forge", "work on forge-skill", or host-native invocation without a task.

A generic phrase such as "use skill" or "work on this skill" binds to Forge only when the context identifies it - otherwise ask which skill is meant and wait.

A named target, mode, or purpose qualifier without an operation is still standby, and the target is held as context.

A request that also names a task enters operation mode, and this procedure does not run.

## Procedure

On a bare `use`, follow `process/skill-update.md` when the request names `improvement`, `development`, or `training`, or makes an explicit update request.
A request naming no mode uses the installed package.
Reuse this session's result for the checkout when available.
Continue with the installed package when the check cannot run.

1. Treat the loaded `SKILL.md` as the enabled state, re-reading it only when it may have changed.
2. Print the enablement response.
3. Present pending questions per `process/decision-modes.md` and wait for any required reply.

## Enablement Response

Confirm the skill is enabled, describe it in one sentence, and name the version from `metadata.version`.

A bare activation lists the operation families and invites the task:

| Operation              | What it covers                                              |
|------------------------|-------------------------------------------------------------|
| Create a skill         | Research a topic and generate a complete skill document set |
| Create a collection    | Generate an index plus independently owned member skills    |
| Analyze a source       | Convert and survey a document into an evidence report       |
| Generate from analysis | Render a skill from recorded analysis or resumed run state  |
| Update a skill         | Propose folding a new source into an existing skill         |
| Maintain the skill     | Changes and session reviews of this skill repository        |

A target-scoped activation answers in one or two lines and asks which operation to run on the target, offering these families as the question's options.

A named mode folds into the opening sentence, such as "enabled in timing mode", and stays armed for the session.

Write the response in the language of the request.

## What Does Not Apply

- No operation classification, parameter resolution, or scan of the target runs.
- Nothing loads beyond the router and this file, except `process/skill-update.md` when its trigger applies, `process/operation-timing.md` for `timing`, `informational`, `verbose`, or `diagnostic`, `process/context-usage.md` for `context usage`, `verbose`, or `diagnostic`, and `process/json-exchange.md` only for `json` or `diagnostic` mode or an explicit JSON request.
  No README, directory index, sibling procedure, or target file loads for activation.
- No file is written, and no plan or edit resumes on assumption.

## Relation To The Modes

Enable mode is the standby state before operation mode and maintenance mode, per `SKILL.md`.
