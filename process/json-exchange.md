# JSON Exchange

## Purpose

> **Scope:** The machine-readable parameter document for pending generation and maintenance questions, and how a returned document is consumed.

> **Key items:** when to emit, document shape, parameter catalog, returned document, autonomous surfaces, authority.

## When To Emit

Emit only for `json` mode ("json", "JSON mode", "work in json mode"), `diagnostic` or `debugging` mode (`verbose` plus this document), or an explicit request for the questions, settings, or parameters as JSON. `verbose`, `timing`, `context usage`, and `informational` never trigger it.
Detection and default resolution run first. The document covers only pending surfaces and never creates one. With no pending surface, nothing emits.

## JSON Mode Output

Order: the fenced `json` document (inline unless the request says where), a short text description of the pending decisions, then the questions themselves per `process/decision-modes.md`.
The document never replaces the question flow or changes the decision mode: interactive mode still asks, and a required approval still needs its own answer. No closing element suppresses a pending question.

## Emitted Document

Top level: `description`, `target`, `task`, `date` (`YYYY-MM-DD`), `time` (`hh:mm:ss` plus timezone offset), and `intake`, an array of parameters.
`target` is the skill directory, collection directory, or source the task centers on, and `task` is one of `create-skill`, `create-collection`, `analyze-source`, `generate-from-analysis`, `update-skill`, or `maintain` - omitted when no task is classified yet.
A key without a value is omitted, never emitted empty, `null`, or as a placeholder. The one exception is `answer`.

Parameter keys, in this order, `default` always last:

| Key           | Meaning                                                                                                                                                                                                                |
|---------------|------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
| `id`          | Stable kebab-case identifier                                                                                                                                                                                           |
| `question`    | The literal question wording                                                                                                                                                                                           |
| `answer`      | Empty reply slot: `""`, or `[]` for `selection`                                                                                                                                                                        |
| `description` | What the parameter controls and the evidence behind its default                                                                                                                                                        |
| `when`        | Optional condition over earlier parameters (`a is X`, `and`, `or`, parentheses). Unsatisfied: not asked, no default, returned answer ignored                                                                           |
| `type`        | `choice`, `selection`, or `text`                                                                                                                                                                                       |
| `menu`        | Letter-keyed options for `choice` and `selection` - sequential `A`, `B`, `C` by default, surface-owned meaningful letters allowed - recommended one marked `(recommended)`, every candidate listed; omitted for `text` |
| `open`        | Whether free text is accepted beyond the menu                                                                                                                                                                          |
| `default`     | Letter or text applied when the answer is empty (array of pre-checked letters for `selection`), never the cancel entry                                                                                                 |

A Forge menu lists at most three candidate options. A decisive gate - approval, permission, or operation-shaping choice - ends its menu with a cancel-class entry (`Cancel - abort the operation` or a surface-owned label), and a parameter-collection question whose empty answer applies meaningful defaults may omit it.
The question limits in `process/decision-modes.md` (candidate limit, paging, `Proceed`) govern prompts - the document always carries the full menu.

Where the host can execute scripts, validate the document with `python3 scripts/validate-intake.py` before presenting it, and correct and re-validate a failing document rather than presenting it as-is.

```json
{
    "description": "Intake parameters for <target>",
    "target": "<skill-or-collection-directory>",
    "task": "create-skill",
    "date": "2026-10-19",
    "time": "13:45:21 GMT+2",
    "intake": [
        {
            "id": "research-depth",
            "question": "How deep should the gathering run go?",
            "answer": "",
            "description": "Sets the gathering bound - the supplied sources already cover the requested scope.",
            "type": "choice",
            "menu": {
                "A": "Focused - the supplied sources only (recommended)",
                "B": "Extended - supplied sources plus approved additions",
                "C": "Cancel - abort the operation"
            },
            "default": "A"
        }
    ]
}
```

## Parameter Catalog

Every pending question surface emits with a stable kebab-case `id`:

| Parameter                 | Type        | Surface                                                              |
|---------------------------|-------------|----------------------------------------------------------------------|
| `skill-selection`         | `choice`    | Generic activation phrase with several candidate skills              |
| `mode-selection`          | `choice`    | Request mixes conflicting enable, operation, and maintenance signals |
| `operation-selection`     | `choice`    | Target-scoped activation pending the operation to run on the target  |
| `skill-shape`             | `choice`    | Single skill versus router for multiple skills when shape is unclear |
| `skill-name`              | `text`      | The generated skill's slug when no safe default exists               |
| `skill-purpose`           | `text`      | One-line purpose and scope for the generated skill                   |
| `target-location`         | `text`      | Output directory for the generated skill or collection               |
| `research-depth`          | `choice`    | Gathering bound: focused, extended, or exhaustive                    |
| `source-selection`        | `selection` | Which inventoried sources enter the gathering plan                   |
| `collection-members`      | `selection` | Which proposed member skills the collection generates                |
| `checkpoint-confirmation` | `choice`    | Material phase checkpoint: proceed, adjust, or cancel                |
| `permission-request`      | `choice`    | A separately gated action: network, install, overwrite, publish      |
| `session-review-approval` | `choice`    | Approve the session-review findings report before applying changes   |

Parameters that mirror `process/forge-workflow.md` decision points follow that document's question wording and option order.
This file describes the envelope, not the questions.

## Returned Document

Accept either the emitted document with `answer` filled, or a `response` key holding an array of `{id, answer}` entries or an object keyed by `id`, standalone or inside a natural-language reply. Surrounding prose is context, not an answer.
A `choice` answer is a menu letter, `selection` an array of letters, `text` literal text.
An empty or missing answer, or "use defaults", applies routine defaults. A required approval stays pending until explicitly answered or resolved by a governing autonomous procedure.
Unknown ids and answers to unsatisfied `when` parameters are ignored. An empty `selection` never advances the surface, and one mixing a no-answer entry with content entries is re-asked.
A document resolving every pending surface is applied without re-asking.
Validation failures - an `answer` letter outside `menu`, a `choice` answer that ignores `Cancel` - re-emit the document with the failure named, then continue the question flow.

## Autonomous Surfaces

A governing autonomous procedure resolves the surfaces it owns to their recommended options, subject to `process/decision-modes.md` and the procedure's permission boundary.
The document carries each resolved value in `answer`, and the reply reports the resolution like an answered question. `verbose` adds the full menu and rationale.
Under `fully autonomous` no question surface emits at all - surfaces that cannot be resolved safely are recorded as skipped decisions, never as empty prompts.

## Authority

The document is the run's single intake surface: a parameter shown in it is not asked again in prose, and a parameter not yet pending does not appear.
It never performs the operation: a filled document is user input of the same rank as an interactive answer, and the permission boundaries of `process/decision-modes.md` still govern what may run without asking.
Answers override defaults but never the governing rule files. Answering in prose instead is always valid.

## What Does Not Apply

- No document without a pending surface.
- The operation catalog answers inline and never emits JSON.
