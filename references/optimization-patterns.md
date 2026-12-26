# Optimization Patterns

## Purpose

> **Scope:** The context-diet taxonomy and restructure recipe for optimizing an existing skill's context consumption

> **Key items:** load-surface model, measurement surfaces, finding classes, restructure patterns, layout variants, verification contract

This file is the evidence layer for `process/skill-optimization.md`.
The procedure cites these tables, it does not restate them.

Load it whenever an optimization run reaches the diagnose or plan stage.

## Contents

| Section               | Line |
|-----------------------|------|
| Load-Surface Model    | 29   |
| Measurement Surfaces  | 46   |
| Finding Classes       | 67   |
| Restructure Patterns  | 142  |
| Layout Variants       | 174  |
| Gates                 | 188  |
| Verification Contract | 196  |
| Fleet Lessons         | 208  |

Read only the sections relevant to the task.

## Load-Surface Model

A skill occupies context on three levels:

- **Metadata** - `name` and `description` load into the host at startup, before any request.
  Every character here costs in every session.
- **Router** - `SKILL.md` loads when the skill is triggered.
  Every section in it costs on every activation, maintenance request, and operation.
- **Resources** - bundled files load on demand. They cost only when a route, procedure, or index names them.

`evals/evals.json` is a resource with a per-run cost - when the regression suite executes, every prompt and expectation list enters the review context.
Compacting the suite trims what each run loads without trimming what it covers.

Optimization moves weight down the model: out of metadata into the router where it belongs, out of the router into on-demand resources, and out of unconditional load paths into conditional ones.

The token budgets in `references/skill-hygiene.md` set the targets - ~100 tokens of metadata, `SKILL.md` under 500 lines and roughly 5,000 tokens, references loaded on demand.

## Measurement Surfaces

`scripts/audit-skill.py --load-profile <target>` reports the surfaces mechanically:

- `description_chars` - frontmatter description length.
- `skill_md_bytes` / `skill_md_lines` - the router's total weight.
- `sections[]` - bytes per `## ` section, showing which sections carry the weight.
- `dir_bytes{}` - per top-level directory totals, the on-demand corpus size.
- `indexes[]` - resource directories carrying a `README.md` index.
- `section_maps{}` - per Markdown file over 100 lines carrying several `## ` sections, its map state (`contents`, `load-note`, `contents+load-note`, or `none`), any mechanical exemption (`artifact-directory`, `changelog`, or `generated-artifact`), and the largest heading-delimited block's lines and bytes - the mechanical `missing-section-map` and `oversize-section` evidence surface.

For the evals surface, `scripts/compact-evals.py <target>` reports `entries`, `expectations`, `bytes`, the candidate findings below, and an `est_savings_bytes` estimate.

For Contents anchors, `scripts/check-contents.py <target>` reports every line-numbered table whose stated lines drifted from the real `## ` headings - its FAIL lines are `stale-section-map` evidence.

Its NOTE lines mark name-only maps that declare no line column and carry nothing to verify.

`--fix` re-anchors only tables whose rows map one-to-one onto the headings.

Baselines are recorded before diagnosis - the report's byte deltas compare against them.

## Finding Classes

| Class                      | Signal                                                                        | Default confidence        |
|----------------------------|-------------------------------------------------------------------------------|---------------------------|
| `description-overrun`      | `description` over ~700 chars, or over the 1024-char limit                    | `HIGH`                    |
| `description-routing-gap`  | Description inside budget but missing routing legs or trigger vocabulary      | `MEDIUM`                  |
| `catalog-duplication`      | Per-file resource listings in `SKILL.md` duplicating indexes                  | `HIGH`                    |
| `missing-index`            | Resource directory without a `README.md` index                                | `HIGH` (astra)            |
| `index-row-no-trigger`     | Index row names a file without a load trigger or read condition               | Contract: `HIGH`/`MEDIUM` |
| `unconditional-load`       | Instructions that bulk-read directories or unnamed files                      | `MEDIUM`                  |
| `deep-load-chain`          | Required resource reachable only through unmediated file-to-file links        | `MEDIUM`                  |
| `load-set-gap`             | Routed load set misses required resources or pulls files no operation needs   | `MEDIUM`                  |
| `trigger-bloat`            | Exhaustive trigger-phrase catalogs in the router                              | `HIGH`                    |
| `contents-overhead`        | Contents table on a file under 100 lines                                      | `HIGH`                    |
| `missing-section-map`      | File over 300 lines with several `## ` sections and no `## Contents` map      | `MEDIUM`                  |
| `oversize-section`         | Largest heading-delimited block exceeds one practical host read               | `MEDIUM`                  |
| `stale-section-map`        | A `## Contents` map's line anchors drifted from the real `## ` headings       | `HIGH`                    |
| `inline-detail`            | Large detail blocks in the router that belong in a resource                   | `MEDIUM`                  |
| `known-concept-exposition` | Prose explains what the model already knows - cost without load value         | `MEDIUM`                  |
| `monolith-reference`       | Reference over ~10 KB with no section-level load note                         | `MEDIUM`                  |
| `exclusive-corpus-merge`   | Resources force-loaded together that disjoint triggers could serve apart      | `MEDIUM`                  |
| `script-read-missignal`    | Script pointer signals a read where running serves or leaves intent ambiguous | `MEDIUM`                  |
| `hot-resource`             | Run-ledger evidence shows the resource loaded on every observed run           | `MEDIUM`                  |
| `cold-resource`            | Run-ledger evidence shows no observed route ever loaded the resource          | `MEDIUM`                  |
| `eval-prompt-duplicate`    | Two entries carrying identical prompts                                        | `HIGH`                    |
| `eval-overlap`             | Prompt pair differing only in phrasing or a mode flag                         | `MEDIUM`                  |
| `eval-expectation-dup`     | One check repeated inside an entry                                            | `HIGH` / `MEDIUM`         |
| `eval-unobservable`        | Check not observable from the reply or run output                             | `MEDIUM`                  |
| `eval-mechanical`          | Check a validator or unit test already guarantees                             | `MEDIUM`                  |

`eval-expectation-dup` classifies `HIGH` verbatim and `MEDIUM` near-verbatim - `scripts/compact-evals.py` reports both shapes, plus `shared_expectation` lines spanning entries that are informational only:
a check repeated across distinct entries is usually deliberate, because each entry is evaluated standalone.

A compaction finding never asks to drop a behavioral surface - one entry stays per distinct route, mode, gate, or boundary the suite covered.

`catalog-duplication` fires when the router enumerates files a directory index can own - an operations route table is registration, not duplication, and never classifies as this finding.

`unconditional-load` covers blanket references ("see `references/` for details") and routes that pull a whole corpus for a narrow request.

`description-routing-gap` fires on a description inside the length budget that still fails routing - a missing what, when, or when-not leg, absent trigger vocabulary, or first-person or user-addressing prose against the shape `references/trigger-design.md` owns - and resolves through the Description diet pattern with `references/trigger-design.md` evidence.

`index-row-no-trigger` resolves the target's own registration contract before classifying.

It classifies `HIGH` only where that contract mandates a load trigger or read condition per index row, `MEDIUM` where the row shape stays contract-open, and never where the contract registers routes in a router table and files in a directory tree instead of per-row index entries.

The fix writes the missing trigger or read condition into the row.

Layout alone is not the contract - a member on the `astra` layout whose own documents register routes in the router plus a tree carries no per-row mandate, so the class never fires there.

`deep-load-chain` fires when a required resource is reachable only by following file-to-file links - one unmediated hop from `SKILL.md` is the bar, and an index the router names mediates the path.

It resolves by registering the file in the owning directory's index or naming it in a conditional router pointer.

`load-set-gap` classifies against the per-route load sets the measure stage records - a set missing resources its route calls for is incomplete, a set provably pulling files no operation needs is over-broad.

`missing-section-map` also fires on a resource file - a `process/` or `references/` document - over 100 lines carrying several `## ` sections with neither a `## Contents` map nor a section-level load note. The under-300 resolution is normally the load note, because a Contents table there can classify `contents-overhead`. A sequential procedure that must be read whole carries neither, unless its sections are phase-scoped for resumable operations. A whole-read rule corpus - a maintenance checklist or a translation direction or glossary whose every section applies once loaded - also carries neither.

`oversize-section` uses the practical low-end host read window - about 800 lines or 45 KiB per read - as review evidence rather than a hard spec limit. It resolves through subsection anchors, mechanical extraction, or a split where ownership permits.

`exclusive-corpus-merge` runs in both directions - mutually exclusive content force-loaded together splits onto disjoint triggers, and files every route co-loads merge - while a corpus shared by all of a small skill's routes classifies `FALSE_POSITIVE`, because forced granularity inflates small skills.

`script-read-missignal` resolves to explicit intent wording - `Run <script>` for execution, `See <script> for <what>` when the source itself is the reference.

`hot-resource` and `cold-resource` classify only on recorded run-ledger load evidence - absent telemetry they never fire and missing evidence is not itself a finding - and they carry `MEDIUM` rather than a lighter tier because promotion into the router and archival stay human-gated under the confidence matrix.

`known-concept-exposition` mirrors the generation-side Context Economy rule in `references/instruction-patterns.md` - prose explaining a concept the model already knows - and stays `MEDIUM` because judging what the model knows is review work.

A finding never fires on structure the target's own contract mandates - a collection index's member roster or a spec router's workflow table is the contract, not bloat.

On a collection target, files the member contract owns as shared skeleton - the contract-mandated procedure and contract files inside each member - are marked out of apply scope before findings classify.

The contract's member-owned-areas list gates whether even a mechanical note on them is drift, so they surface as proposals to the collection, never member-local patches.

A finding inside a verbatim-vendored file - an external corpus shipped unmodified - classifies `vendored-drift` and stays report-only: internal drift fixes land upstream and re-sync into the member, and local patches to vendored content are forbidden.

## Restructure Patterns

- **Resource-map relocation** - per-file catalogs leave `SKILL.md` for the owning directory's `README.md` index. The router keeps a compact map table:
  directory, its index, what it holds. Routed procedures stay registered as operations-table rows.
- **Index per directory** - every resource directory gains a `README.md` index naming each file with its load trigger when the target's conventions allow.
  A target whose own contract registers resources in the router plus a directory tree needs no per-directory index - its absence classifies `FALSE_POSITIVE`, never `missing-index`.
- **Conditional pointers** - references resolve through the index or through "read `<file>` when `<condition>`" wording, never blanket directory references.
- **Run-read signaling** - script pointers state intent explicitly: `Run <script>` for execution, `See <script> for <what>` when the source itself is the reference.
- **Description diet** - the description answers what the skill does, when to use it, and when not to use it, in the shape `references/trigger-design.md` owns, with concrete trigger keywords.
  Compress under the ~600-char diet ceiling while keeping the trigger vocabulary - every removed phrase must leave its routing family covered, and the when-not leg stays:
  a description in the 600-700 corridor still exceeds the ~100-token metadata tier, so the leg and the compression apply together, never as alternatives.
- **Trigger compression** - keyword lists compress to one line per family plus the near-miss list.
  Scope-match wording carries the coverage.
- **Router-table compression** - operation rows name operation families and their entry resources. Exhaustive synonyms and downstream resources live in the operations catalog or the routed procedure. Because width-aligned Markdown pads every row to the widest cell, reduce the maximum cell width or split a wide table by family - shortening a non-maximum cell only changes padding. No operation row, route, gate, or boundary is dropped.
- **Contents threshold** - always-loaded entry files gain no Contents table as a context optimization. Slim or relocate their detail instead. Files under 100 lines carry none. Sequential procedures from 100 to 300 lines normally carry none unless their sections are phase-scoped for resumable operations. Whole-read rule corpora such as maintenance checklists and translation direction or glossary files carry none when every section applies once loaded. Independent references from 100 to 300 lines carry a selective-reading note or a compact line-numbered map when traffic justifies it. Operational reference files over 300 lines require a line-numbered map unless they are examples, templates, changelogs, or generated artifacts.
- **Section-map retrofit** - a file over 300 lines gains a `## Contents` map placed directly under its front matter.
  The map has one row per `## ` section carrying the heading's line number. Self-describing headings need only compact `Section | Line` rows. Ambiguous headings add a `Read when` trigger or coverage column - `Always -` for sections every task reads, `When ...` for task-scoped sections, `Reference -` for lookup material.
  Add subsection rows when a file or section exceeds one host read, and split the resource where ownership permits.
  The map closes with the instruction to read only the sections whose trigger matches the task.
  `scripts/check-contents.py --fix` re-anchors one-to-one maps mechanically. Grouped, selective, or wrongly shaped tables are corrected by hand.
  A collection that separates these responsibilities assigns Markdown form and localized labels to its Markdown-authoring member and budget policy plus validation tooling to its skill-governance member. A standalone skill may own both.
- **Shared-copy slimming** - when several packages carry copies of one procedure, compare the copies first. For copies that differ only in names, rewrite one canonical text with name placeholders, keep required headings and validator marker strings, substitute it mechanically into every copy, template, and test mirror, and run each package's validators. Reconcile copies that diverged further by hand, never by overwrite. Each package keeps its own copy - never extract a file that standalone packages would have to share.
- **Inline-detail extraction** - detail blocks over a few lines move from the router into a `process/` or `references/` file the route names on demand.
- **Corpus-domain split** - a resource serving mutually exclusive operations splits per domain so each half loads on its own trigger, and the sibling direction merges files every route co-loads.
  Split depth matches skill size - forced granularity inflates small skills.
- **Section-level reads** - references over ~10 KB, and resource files over 100 lines carrying several `## ` sections, gain a load note directing readers to grep the section they need.
- **Load-discipline clause** - the router states it plainly:
  load only the file a route names plus the files it names in turn, indexes resolve names on demand, nothing bulk-reads.
- **Evals compaction** - prompt-duplicate entries merge into one carrying the union of their expected-output facets and expectations, near-verbatim checks consolidate into a single check, and checks a validator or unit test already guarantees drop out.
  The schema survives the rewrite: `skill_name` matches the router frontmatter, ids stay unique and sequential, `files` keeps its array, and the file's own JSON indent convention, literal non-ASCII, plus the trailing newline are preserved.
  `est_savings_bytes` is an upper bound - union edits keep part of the merged weight.

## Layout Variants

| Layout    | What the run applies                                          |
|-----------|---------------------------------------------------------------|
| `astra`   | Full index contract - every resource directory indexes, the   |
|           | resource map carries index paths                              |
| `spec`    | Slim router plus an optional `references/` split, validated   |
|           | against the `spec` profile - no member-contract files added   |
| `plugin`  | Optimize the wrapped `spec` skill payload, never the manifest |
| `foreign` | Report only - patterns are proposed, nothing is applied       |

A collection target audits per member.
Findings land as proposals inside each member's own repository - the collection's membership contract decides where mutations run, per `process/project-housekeeping.md`.

## Gates

The confidence matrix, apply gates, and safety rules of `references/skill-hygiene.md` govern every mutation - they are cited, not restated.

The behavioral-preservation prime rule applies with full force:
optimization changes how a skill is instructed, never what it does.
A restructure that drops a route, a gate, or a boundary is a defect, not a diet.

## Verification Contract

A run is verified when:

- Every routed path and registered resource still resolves - no operation row, procedure, or referenced file was lost.
- Every affected route's load set re-resolves through the router or an index it names, and no route gained an unmediated `deep-load-chain` hop - index-mediated paths count as resolved.
- Every `## ` heading an index or Contents anchors still exists - `scripts/check-contents.py` verifies the line anchors mechanically.
- The target's own validation suite and `scripts/validate-skill.py --profile
  <detected>` pass as before, or better.
- The byte delta per surface is reported against the recorded baseline - description, `SKILL.md`, and each touched directory.
- An evals compaction verifies its coverage set - the behavioral surfaces each entry covered before the rewrite are enumerated, the compacted suite still covers all of them, and a compaction that drops coverage is a defect, not a diet.

## Fleet Lessons

Lessons recorded from the first full-collection optimization pass - they apply whenever several members or a whole collection is refactored in one operation.

- Formatting-only drift masquerades as semantic drift. Hard-wrapped copies of the same text differ byte-wise from unwrapped ones, so strip wrapping and punctuation before measuring copy drift - byte or line similarity alone invents divergences that do not exist.
- Exact validator markers are API contracts. When a checker matches literal phrases, table shapes, or section names, every condensation must keep those strings verbatim - treat them as load-bearing and test the checker before and after, not just the prose.
- Templates and shipped copies need one canonical owner. When a procedure exists both as a generation template and as per-member files, one side drifts. Pick the template as canonical, regenerate or drift-check the copies, and never condense one side without the other.
- Corpus reduction is not context reduction. Most duplication sits in files never loaded together, or in copies each skill needs to stand alone. Measure savings per route's load set, not per repository - a large corpus cut can save nothing at runtime, and a small one on a hot file can save a lot.
- Self-containment trades duplication against lazy loads. Extracting shared text into a common file saves bytes only when the loading routes overlap. For hermetic files that copy alone into foreign projects, extraction is impossible by design.
- Contents maps cost twice. Line-numbered contents tables cost tokens in every load and maintenance effort in every edit - keep them only where they steer partial reading, and re-anchor them mechanically after every edit.
- Parallel member passes need atomic tasks and verification. Bounded per-member agents writing in parallel can die mid-write with valid-looking partial output. Snapshot dirty trees first, give each writer one atomic surface, read validator output rather than exit codes, and review semantics before the next wave.
- Pre-existing and user edits are inputs, not noise. Classify uncommitted work before batch rewriting, and treat user edits made during the operation as authoritative - merge missing semantics into them instead of overwriting.
