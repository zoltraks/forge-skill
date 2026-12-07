# Operations Catalog

## Purpose

> **Scope:** Response contract for requests that ask for the skill's complete list of operations

> **Key items:** catalog triggers, canonical operations table, inline delivery

This file defines the answer produced when the request asks what operations the skill performs or assists with.

Follow it when the request says "list all operations", "show all capabilities", "what operations can this skill perform", "list everything this skill can do", or an equivalent.

## When This Applies

The request names the skill and asks for the complete list of its operations.

A partial question - "can forge convert a PDF" - is not a catalog request.

Answer it directly instead of reproducing the table.

The catalog is a query surface, not a task - no pipeline phase, housekeeping stage, or run-state machinery runs.

Use the installed catalog for this query.

## The Catalog

Answer with the operations table below, reproduced inline and re-aligned to source width when the request's language changes the cell text.

| Operation          | Family   | What it covers                                                    |
|--------------------|----------|-------------------------------------------------------------------|
| create a skill     | Create   | research a topic and generate a complete skill document set       |
| spec skill         | Create   | portable, minimal, spec-conformant package                        |
| plugin package     | Create   | Claude Code plugin or marketplace entry                           |
| collection         | Create   | generate an index plus independently owned member skills          |
| analyze a source   | Source   | convert and survey a document into an evidence report             |
| convert a source   | Source   | local source conversion through an approved converter             |
| generate from run  | Source   | render a skill from recorded analysis or resumed run state        |
| update with source | Source   | propose folding a new source into an existing skill               |
| migrate layouts    | Layout   | adopt into astra, export to spec, package as plugin               |
| audit              | Govern   | read-only evaluation of instructions, routes, and package hygiene |
| housekeep          | Govern   | clean or reorganize a skill or collection                         |
| assess and improve | Govern   | trace routes, assess context and portability, verify repairs      |
| optimize           | Govern   | context-diet restructure of a named skill                         |
| trigger tuning     | Govern   | deterministic query-replay review of a skill description          |
| optimize documents | Govern   | staged prose optimization of skill documents, validated per file  |
| intake analysis    | Govern   | trace agent intake paths and context cost, arc42-shaped report    |
| inventory          | Govern   | multi-root skill discovery and drift check                        |
| sync shared files  | Govern   | cross-checkout shared-file drift report and canonical sync        |
| heal               | Govern   | evidence-gated repair of a named external skill                   |
| validate           | Govern   | check a skill against the generation contract                     |
| enablement         | Enable   | bare-activation standby with version and operations table         |
| self-update check  | Enable   | upstream check on working modes or explicit request               |
| operations catalog | Enable   | this table                                                        |
| knowledge transfer | Maintain | verified external-source knowledge adopted into Forge's rules     |
| skill maintenance  | Maintain | changes and session reviews of this skill repository              |

## Response

Deliver the catalog inline.

Write the response in the language of the request - family and operation names render in that language while the `Family` column keeps its canonical grouping.

Close with one line inviting a task request.

## What Does Not Apply

- No pipeline phase, housekeeping stage, or run-state machinery runs - the request named a query.
- No rule files beyond the router and this file load.
  The catalog table is canonical and is not rebuilt by rescanning the repository.
- No file is written and no target is surveyed.
