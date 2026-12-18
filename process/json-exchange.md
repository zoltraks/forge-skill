# JSON Parameter Exchange

## Purpose

> **Scope:** Format pending generation and maintenance decisions and their answers as machine-readable parameter documents.

> **Key items:** emission trigger, JSON mode output, emitted document, parameter catalog, returned document, authority

This file defines how Forge exposes its intake questions as JSON and how it consumes JSON answers.

## Contents

| Section             | Line |
|---------------------|------|
| When To Emit        | 26   |
| JSON Mode Output    | 35   |
| Emitted Document    | 57   |
| Parameter Catalog   | 120  |
| Returned Document   | 143  |
| Autonomous Surfaces | 168  |
| Authority           | 178  |
| What Does Not Apply | 185  |

Read only the sections relevant to the task.

## When To Emit

When the request asks for the questions, settings, or parameters "in JSON", "as JSON", or another machine-readable format, emit a parameter document and keep the selected interaction mode.

Detection and default resolution still run first:
the document contains only the questions pending in this session.

Emit the document where the request directs - inline in the response by default, inside a fenced `json` block.

## JSON Mode Output

When the request names `json` mode - "json", "JSON mode", "work in json mode", or an equivalent - or `diagnostic` mode, also `debugging`, emit the parameter document alongside the question prompts.
Diagnostic mode is `verbose` plus this document.

JSON and diagnostic modes, and an explicit request for the questions in JSON per When To Emit, are the only triggers of the document.
The `verbose`, `timing`, `context usage`, and `informational` modes never trigger this emission.
They arm only their own reporting surfaces and the closing reports in `process/context-usage.md` and `process/operation-timing.md`.

The document covers only pending surfaces.
It exposes the intake state and never creates a question.

When no surface is pending, nothing emits - no parameter document, no pending-decisions note, and no question prompts.

Emit the JSON document first, then a text description of the pending decisions, then any prompts required by the interaction mode.

In interactive mode, ask pending questions through the host's question mechanism when available and ask directly otherwise.

In non-interactive mode, present the pending decisions and choices in the document and await an explicit reply without opening a host prompt.

Reissue a pending question when the user asks to see it again, using the current mode per `process/decision-modes.md`.

## Emitted Document

The document carries a `description`, context fields (`target`, `task`, `date`, `time`), and an `intake` array.

- `target` - the skill directory, collection directory, or source the task centers on.
- `task` - the classified task: `create-skill`, `create-collection`, `analyze-source`, `generate-from-analysis`, `update-skill`, or `maintain`.
- `date` - the current day in `YYYY-MM-DD` format.
- `time` - the local time in `hh:mm:ss` followed by the timezone offset.

The `task` is omitted when no task is classified yet - enable mode has none.

A key without a value is omitted - never emitted as an empty string, `null`, or a placeholder such as an unread clock, so an unclassified `task` or an unavailable `time` drops out.

The one exception is `answer`, the reply placeholder described below.

Each parameter object keeps a fixed key order: `id`, `question`, `answer`, `description`, optional `when`, `type`, `menu`, `open`, `default` - the `default` key is always the last key of the object.

- `id` - a stable kebab-case identifier for the parameter.
- `question` - the literal question wording presented to the answering side.
- `answer` - the reply placeholder, always present and empty right after `question` - an empty string, or an empty array for `selection` - so the whole document can return with it filled.
  The answering side may strip the returned document down to `id` and `answer` pairs.
- `description` - what the parameter controls and the detection evidence behind its default.
- `when` - an optional condition under which the parameter is asked, written as clauses such as `research-depth is A` joined by `and` or `or` and grouped with parentheses. A parameter whose `when` is unsatisfied is skipped - it is not asked, applies no `default`, and ignores any returned answer.
  `when` may reference only parameters listed earlier in `intake`.
- `type` - `choice` for a single-option answer taken from `menu`, `selection` when multiple options may be chosen, or `text` for free input.
- `menu` - required for `choice` and `selection` types and omitted for `text`, letter-keyed (`A`, `B`, `C`, ...), and the recommended option label carries "(recommended)".
  A menu lists at most three candidate options plus a trailing `Cancel - abort the operation` entry, and `Cancel` is never the `default`.
- `open` - whether the answer is open to free text beyond the listed options.
- `default` - the recommendation. A routine question may apply it when the answer stays empty, and a `selection` uses an array of pre-checked option letters.

The same menu rules apply to the emitted document and to interactive questions asked without JSON:

- A question lists at most four entries, ending with a cancel-class entry - `Cancel` or a member-owned label such as `Pause`, `Skip`, or `Stop`.
  A cancel-class answer means no answer - the operation pauses for the next user prompt, and a later `repeat` re-asks the last question and continues.
- Five or more candidates page the question - a non-final page ends with a `Next` continuation entry, the final page carries the cancel entry, and a page asks only after `Next` was selected.
  The emitted document still carries the full menu - paging is a prompt-side mechanism only.
- A `Proceed` entry may replace the cancel entry where skipping is meaningful. It accepts routine recommendations and leaves required approvals pending.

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

A returned JSON document answers the pending surfaces by `id`, in either of two forms.

The first form is the emitted document itself with `answer` fields filled.

The second form carries a `response` key - either an array of entry objects or a condensed object keyed by parameter `id`.
Each array entry requires only `id` and `answer` - an option letter for `choice`, an array of letters for `selection`, or free text for `text`.
other keys may be echoed or omitted.

An empty or missing `answer` - including an `id` absent from the condensed object - applies the routine parameter's `default`.
Entries or keys with an unknown `id` are ignored, as is an answer for a parameter whose `when` is unsatisfied.
Answering "use defaults" applies routine defaults only.

In interactive and non-interactive mode, a required approval needs an explicit choice for that gate. An empty answer, an omitted answer, a default, or `Proceed` leaves it pending.

A returned document is accepted whenever it appears - on any question surface, on its own or embedded inside a natural-language reply.
Natural language surrounding the document is treated as supplementary context, not as part of the answers.

Answers arriving as prompt selections or natural-language responses are equivalent.

A returned document that resolves every pending surface is applied without re-asking.

Validation failures - an `answer` letter outside `menu`, a `selection` carrying no entry, a `selection` mixing a no-answer entry (`None` or the cancel entry) with content entries, a `choice` answer that ignores `Cancel` - re-emit the document with the failure named, then continue the question flow.

## Autonomous Surfaces

A governing autonomous procedure can resolve the surfaces it owns to their recommended options without waiting, subject to `process/decision-modes.md` and the procedure's permission boundary.

The document emits with the resolved value in `answer` instead of the empty string, and the resolution is reported in the reply like an answered question.

A verbose flag additionally reports the full `menu` and the rationale behind each resolved default.

Under `fully autonomous` no question surface emits at all - surfaces that cannot be resolved safely are recorded as skipped decisions, never as empty prompts.

## Authority

The emitted document describes pending decisions.
It never performs the operation.

A filled document returned with answers is user input of the same rank as an interactive answer - the permission boundaries of `process/decision-modes.md` still govern what may run without asking.

## What Does Not Apply

- No parameter document emits while no question surface is pending.
- The catalog is not a parameter surface - `process/operation-catalog.md` answers inline and never emits JSON.
