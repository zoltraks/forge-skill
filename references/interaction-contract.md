# Interaction Contract

## Purpose

> **Scope:** The question-surface contract a skill teaches its agent - detection signals for audits and per-layout repair shapes for healing

> **Key items:** delivery channel, proposal follow-up, menu shape, paging, cancel class, multi-answer exclusivity, proceed variant, resume, JSON parity

This file is the canonical definition of how a skill instructs its agent to ask the user for confirmation or selection.

The housekeeping and healing procedures load it when an audit or repair reaches a question-surface finding.

## Contents

| Section              | Line |
|----------------------|------|
| The Contract         | 24   |
| Detection            | 87   |
| Repair Shapes        | 101  |
| Confidence And Gates | 114  |

Read only the sections relevant to the task.

## The Contract

Interactive intake is the default.

Explicit non-interactive intake presents the decision and awaits a reply without opening a host prompt.

Every pending material confirmation or selection carries explicit options.

A required approval stays pending until the user expressly answers it or an eligible autonomous procedure resolves it.

**Delivery channel**

A question in interactive mode is delivered through the host's own question mechanism whenever available, including questions also shown in a prose plan, summary report, JSON document, or verbose output.

Ask directly when the host cannot deliver an interactive prompt.

In non-interactive mode, present each pending decision and its choices in prose or JSON and wait for an explicit reply.

A report that ends on unapplied proposals closes by asking whether to proceed and with which part - through the host's question mechanism in interactive mode when available, directly when no prompt is available, or in prose or JSON in non-interactive mode - never with a passive offer.

Every appended question names its recommendation.

A question appended under the verbose mode also states what the question decides and the consequences each answer carries.

**Menu shape**

- One question carries at most four selectable entries.
- The last entry is usually a cancel-class option - `Cancel`, `Pause`, `Skip`, `None`, `Break`, `Stop` - which means no answer was given and the operation pauses for the next user prompt.
- A `Proceed` entry may replace the cancel entry where skipping is meaningful. It accepts routine recommendations and leaves required approvals pending, as do blank or omitted answers and defaults.
- Questions are single-answer or multi-answer - the surface states which it is.

**Paging**

A decision carrying five or more candidates splits into sequential questions.

Non-final pages end with a `Next` continuation entry, the final page carries the cancel-class entry, and a page emits only when `Next` was actually selected - at every point the user may cancel and the agent sends nothing.

A five-option decision over `A`, `B`, `C`, `D`, `E` pages as:

- Question one: `A`, `B`, `C`, `Next`.
- Question two, shown only after `Next` was selected: `D`, `E`, `Cancel`.

**Multi-answer exclusivity**

A no-answer entry never mixes with content entries.

A selection combining `None` with `A` or `B` conflicts - the agent warns and repeats the question rather than resolving the mix itself.

A cancel-class selection ends the questionnaire immediately.

**Resume**

On `repeat`, reissue the pending gate or the last canceled question in the current mode.

**JSON parity**

A skill whose intake runs a JSON parameter exchange carries the same rules in both directions:

- Emitted menus stay letter-keyed and bounded.
- The cancel entry is last and never the default.
- Returned answers that mix a no-answer entry with content entries re-emit or warn the same way.
- A returned document is accepted on any surface per the skill's own exchange contract.

## Detection

Classify the target's corpus for question-surface coverage.

- **Present** - a recorded contract names the delivery channel, proposal follow-up, the menu shape, the cancel class, multi-answer exclusivity, and resume - astra-layout members normally carry it inside their interaction-mode and JSON-exchange surfaces.
- **Partial** - questions are asked but one or more rules are unrecorded - the gap names each missing rule, never the whole contract.
- **Absent** - no question-surface instruction exists anywhere in the corpus.

Observed transcripts outweigh recorded text.

Classify an interactive run that omits an available host prompt as a delivery gap, including when its options appeared in JSON or prose.

A skill that never asks questions - a purely mechanical generator, a validator wrapper - has no surface to cover and reports `FALSE_POSITIVE`.

## Repair Shapes

The repair inserts the smallest compatible contract in the target's own document shape.

| Target layout  | Repair shape                                                                                            |
|----------------|---------------------------------------------------------------------------------------------------------|
| Astra member   | Extend the member-owned sections of its interaction-mode and JSON-exchange surfaces, skeleton untouched |
| Spec skill     | A compact question-surface section in `SKILL.md` or the skill's own rules file                          |
| Plugin package | The same compact section in the package's instruction file                                              |
| Foreign        | Report the gap only - no mutation proposal                                                              |

The repair text keeps the member-owned vocabulary the target already uses - a target calling its cancel entry `Skip` keeps `Skip`, it is not rewritten to `Cancel`.

## Confidence And Gates

Detection confidence follows `references/skill-hygiene.md`.

- `HIGH` - no question-surface instruction found and the skill demonstrably asks questions.
- `MEDIUM` - a partial contract, or presence unclear without running the skill.
- `FALSE_POSITIVE` - the contract is present, recorded variance covers the difference, or the skill has no question surfaces.

Every repair is behavior-touching - it changes what the skill's agent is instructed to do - so it gates on human approval with the replay evidence the healing procedure requires.
