# MCP Integration

## Purpose

> **Scope:** The boundary between what belongs in an MCP server and what belongs in a generated skill, plus the rules for a skill that consumes MCP tools

> **Key items:** the access-versus-know-how decision rule, boundary anti-patterns, fully qualified tool references, MCP-served skills

Load this file in phase 2 when the domain evidence involves external services, live state, authentication, or MCP tools - it decides which capabilities the generated skill teaches and which it delegates to a server.

## The Decision Rule

MCP is access - tools, authentication, and live state.

A skill is know-how - procedures, judgment, terminology, and workflow order.

The placement test: a capability that changes when the world changes belongs in an MCP server, and a capability that changes when the process changes belongs in the skill.

The world side of an integration is what moves without the agent - a database's current schema, an authenticated API session, the open ticket queue - because a procedure that embeds them rots with the next external change.

The process side is what stays when the external system moves - the order of review steps, the phrasing standard for a commit message, the judgment of when to escalate.

A skill that needs the world side references the server that provides it, and never inlines a snapshot of live state as a substitute for access.

When the evidence carries both sides, generation emits the skill's know-how and records the server dependency in the architecture document - Forge authors skills, not MCP servers.

## Anti-Patterns

Two placements fail in both directions:

- Never credentials in a skill - a skill is static, shareable, often committed text, so a secret embedded in it leaks with every copy and cannot rotate.
  Credentials live in the server's own configuration or in environment variables, never in skill files.
- Never long procedures in MCP tool descriptions - a tool description exists so the host can select the tool, and a procedure buried in it bypasses progressive disclosure, loads with every conversation the server joins, and escapes the skill's routing and validation surface.
  The description carries what the tool does and when to call it, the procedure belongs in the skill.

## Referencing MCP Tools

A skill that calls MCP tools uses fully qualified tool names in the `ServerName:tool_name` form - `GitHub:create_issue`, not bare `create_issue` - because an unprefixed name can fail to resolve when several servers are connected.

The dependency is stated, never assumed - the skill names the server it expects, and a run that finds the server absent treats it as a blocked precondition rather than improvising around the missing access.

The naming rule follows [the Anthropic authoring guide](https://platform.claude.com/docs/en/agents-and-tools/agent-skills/best-practices.md), checked against a local snapshot taken on 2026-12-26.

## MCP-Served Skills

Under SEP-2640 an MCP server can serve skills through its resources - the extension is Final, and host support is rolling out.

This is a distribution channel, not a different authoring contract - Forge keeps generating the filesystem spec package, and a host that has not rolled out support loads nothing through the channel.

When the channel matters to a generation decision, verify the target host's current support against its documentation and record the checked source in the run ledger.
