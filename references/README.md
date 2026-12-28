# References

## Purpose

> **Scope:** Index of the evidence and convention references under `references/`

> **Key items:** load triggers, authority levels

Load a reference only when the pipeline phase that needs it runs - phase 0 loads the two contract files, later phases load on demand.

A large reference loads by section, not whole - `skill-hygiene.md` is read per finding class:
grep the class heading and read that section only.

## Index

| File                       | Load when                                                                                 |
|----------------------------|-------------------------------------------------------------------------------------------|
| `layout-profiles.md`       | Phase 0 - resolving the layout profile - and phase 2                                      |
| `astra-conventions.md`     | Phase 0 and the phase 2 compatibility matrix (`astra`)                                    |
| `skills-specification.md`  | Phase 0 and frontmatter writing or validation (`spec`)                                    |
| `skill-anatomy.md`         | Phase 2 - deciding what the generated skill contains                                      |
| `instruction-patterns.md`  | Phase 2 - designing procedures and instruction quality                                    |
| `trigger-design.md`        | Phase 2 - writing descriptions, keywords, and near misses                                 |
| `evaluation-design.md`     | Phase 2 - designing the eval set except Running Evals - phase 3 case runs, phase 4 advice |
| `template-standards.md`    | Phase 2 - evidence of published-standard documents                                        |
| `mcp-integration.md`       | Phase 2 - evidence carrying external services, live state, or MCP tools                   |
| `markitdown-reference.md`  | Phase 1 - any binary or markup source conversion                                          |
| `research-methods.md`      | Phase 1 - classifying the research and picking depth                                      |
| `source-integrity.md`      | Phase 1 - every external source, also phase 3 fill review                                 |
| `skill-hygiene.md`         | Housekeeping and healing runs - audit taxonomy and gates                                  |
| `optimization-patterns.md` | Optimization runs - load surfaces, findings, patterns                                     |
| `intake-analysis.md`       | Intake analysis - host loading facts, budgets, estimator                                  |
| `platform-paths.md`        | Multi-root inventory, precedence, and portability rules                                   |
| `interaction-contract.md`  | Housekeeping and healing runs - question-surface findings                                 |

## Authority

`layout-profiles.md`, `astra-conventions.md`, and `skills-specification.md` are contractual - generated output must satisfy the profile they define.
The rest are methodological guidance the agent applies with judgment.
