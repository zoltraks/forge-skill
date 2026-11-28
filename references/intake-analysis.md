# Intake Analysis Reference

## Purpose

> **Scope:** Host loading facts and estimation rules behind `scripts/trace-intake.py`.

> **Key items:** ambient surfaces per host, skill disclosure levels, token estimate,
> diagram limits, sources

Load this file when a trace result needs explaining or a host rule needs checking.
The facts were checked against the vendors' documentation on 2026-11-28 - recheck a fact before it
decides a finding, because host behavior changes between releases.

## Ambient Surfaces

| Host        | Loaded at session start                                                                                                        | Loaded on demand                                                |
|-------------|--------------------------------------------------------------------------------------------------------------------------------|-----------------------------------------------------------------|
| Claude Code | `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` above the working directory, `@` imports, `.claude/rules/` without `paths` | subdirectory `CLAUDE.md`, path-scoped rules, skill bodies       |
| Codex       | one `AGENTS.override.md` or `AGENTS.md` per directory from the project root down, 32 KiB combined                              | -                                                               |
| Cursor      | `.cursor/rules/*.mdc` with `alwaysApply: true`, root `AGENTS.md`                                                               | glob, description, and manual rules, nested `AGENTS.md`         |
| Copilot     | `.github/copilot-instructions.md`, nearest `AGENTS.md`                                                                         | `.github/instructions/*.instructions.md` by `applyTo`           |
| Gemini CLI  | `GEMINI.md` from the project root down, `@` imports, names set by `context.fileName`                                           | -                                                               |
| Skills host | `name` and `description` of every installed skill                                                                              | `SKILL.md` body on activation, resources when a step needs them |

Claude Code reads `AGENTS.md` only when no `CLAUDE.md` exists, or through an `@AGENTS.md` import.

Imports load together with the importing file and save no context. Claude Code follows them four
hops deep.

## Budgets

| Surface            | Guidance                             | Source       |
|--------------------|--------------------------------------|--------------|
| Skill metadata     | about 100 tokens per skill           | Agent Skills |
| `SKILL.md` body    | under 500 lines and 5,000 tokens     | Agent Skills |
| `description`      | at most 1,024 characters             | Agent Skills |
| Skill listing      | truncated at 1,536 characters        | Claude Code  |
| `CLAUDE.md`        | under 200 lines                      | Claude Code  |
| Cursor rule        | under 500 lines                      | Cursor       |
| Codex project docs | 32 KiB combined                      | Codex        |
| Ambient total      | 5,000 tokens - this skill's default  | Forge        |
| Required path      | 20,000 tokens - this skill's default | Forge        |

## Token Estimate

The estimate is about four characters per token for ASCII text and about two for non-ASCII
characters, reported as a range of -20% to +35%.

Four characters per token is documented for English prose only.
Code, Polish, and other diacritic-heavy text run denser, and newer Claude tokenizers produce about
30% more tokens for the same text.

An exact count needs the model vendor's token-counting service, which needs network access and is
never called by this skill.

## Diagram Limits

Mermaid documents no node limit beyond its 500-edge and 50,000-character defaults.

Flowchart layout ignores a requested grid - a subgraph's direction and invisible links do not
stack its blocks into a column. The `block-beta` diagram places blocks on an exact grid,
so every report diagram uses it.

Mermaid 11.4.1 carries `block-beta` parser state between diagrams rendered by one call of
`mermaid.run()` - later diagrams repeat earlier blocks or render empty.
HTML reports therefore draw diagrams as inline SVG, and only Markdown reports carry Mermaid source,
where each viewer renders blocks separately.
This skill keeps each diagram to at most five groups of ten blocks, or one chain of ten steps,
so a diagram fits the reading column without scrolling.

## Sources

- Claude Code memory: https://code.claude.com/docs/en/memory
- Claude Code skills: https://code.claude.com/docs/en/skills
- Codex AGENTS.md: https://learn.chatgpt.com/docs/agent-configuration/agents-md
- Cursor rules: https://cursor.com/docs/context/rules
- GitHub Copilot repository instructions:
  https://docs.github.com/en/copilot/how-tos/configure-custom-instructions/add-repository-instructions
- Gemini CLI context files: https://google-gemini.github.io/gemini-cli/docs/cli/gemini-md.html
- Agent Skills specification: https://agentskills.io/specification
- Context engineering: https://www.anthropic.com/engineering/effective-context-engineering-for-ai-agents
- Token counting: https://platform.claude.com/docs/en/build-with-claude/token-counting
- arc42 overview: https://arc42.org/overview
- Claude Code context window: https://code.claude.com/docs/en/context-window
- Claude Code costs and usage recommendations: https://code.claude.com/docs/en/costs
- Mermaid configuration: https://mermaid.js.org/config/schema-docs/config.html
