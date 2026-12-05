# Parallel Execution

## Purpose

> **Scope:** Delegation model for splitting large document work across parallel scout agents when the host environment supports subagents

> **Key items:** applicability, scout roles, scout contract, worker envelopes, merge discipline, provenance, sequential fallback

This file defines how Forge splits a large work surface across parallel agents for wall-clock efficiency.

It applies inside the document workflows - the procedure order and output contract are unchanged.

## Applicability

Use parallel execution when two conditions hold.

- The work surface is large - a document past roughly two thousand lines, a multi-document review, or a repository-wide evidence sweep.
- The host agent supports delegating bounded tasks to subagents or equivalent parallel workers.

When either condition fails, the workflow runs sequentially unchanged.

Parallelism never changes what is produced - it changes only who reads or drafts the evidence.

## Scout Roles

Choose roles from the pool per request shape, merging roles when the surface is small.
State which roles ran and why in the delivery.

| Role            | Focus                                                          |
|-----------------|----------------------------------------------------------------|
| `source-reader` | Read one authorized source range and return extracted evidence |
| `inventory`     | Read-only target map: files, layouts, registered resources     |
| `draft`         | Draft one named template region or evidence section to scratch |

## Scout Contract

Every scout prompt carries the same invariants.

- Scouts never edit the live document or the skill repository - evidence scouts are read-only, and drafting scouts write only to their assigned scratch path.
- The scout returns findings or drafts as text in its reply, with `file:line` or section evidence for every claim, and closes with the structured envelope below.
- The brief scopes the work to named boundaries - a chapter, a checklist family, a file set - and names the generated trees to skip.
- The brief narrows the evidence surface to the assignment: a scout reads only the files and sections its brief names plus the local context they pull in, cites only the sources the brief supplies, and a scout that needs material outside its scope reports the need instead of widening the search.
- A work item that does not constrain its own search is malformed - the scout abstains on it with the reason, and the parent drops or re-scopes it.
  Scope is never widened to compensate for a malformed assignment.
- The brief carries the context already resolved upstream - document type, methodology, conventions - so a scout never re-derives decisions the parent already locked.
- A scout that cannot finish reports partial coverage and the gap it hit - the parent covers the gap itself.

## Worker Envelopes

Every scout reply closes with a structured envelope, so collection is mechanical rather than interpretive:

| Field    | Content                                                                          |
|----------|----------------------------------------------------------------------------------|
| ids      | The assignment or reference ids the brief handed the worker                      |
| status   | `complete`, `partial`, or `abstain`                                              |
| findings | One line per finding or draft, each carrying its `file:line` or section evidence |
| gap      | For `partial` or `abstain`, what is missing and why                              |

The envelope serializes as labeled lines at the reply's tail - the ids line, the status line, one line per finding, and the gap line when the status is not `complete` - and a brief may tighten this shape further, never loosen it.

The parent collects against the envelope, not the prose around it - the prose carries the detail, the envelope carries the contract, and a reply without its envelope is a failed worker output rather than evidence.

## Merge Discipline

The parent agent owns synthesis and is the single writer of the deliverable.

Collection is deterministic and its failures are loud: an expected worker output that is missing, duplicated, or carrying an unknown or mismatched assignment or reference id fails the collection step, and the parent re-runs the worker or covers the gap itself - a silent drop, an invented output, or a guessed id is a defect, not a merge.

Deduplicate overlapping scout output, ranking items more than one scout surfaced higher.

Keep conflicting readings as both readings with their evidence - never silently pick one.

Merge regions in document order, and run a global reconciliation pass over the merged whole - document-wide invariants re-verify after the merge, and this step is mandatory, not optional.

## Provenance

The delivery records that scouts ran - roles used, scout count, and any gap the parent filled directly.

The delivery surfaces negative results with their reasons - assignments that were skipped, dropped as malformed, or abstained on appear with the cause, because silence about what was not done reads as coverage that never happened.

A finding never cites "the scout" as evidence - the `file:line` or section reference is the evidence.

## Sequential Fallback

Without subagent capability the parent performs every scout role itself in the order the work demands - the role list becomes a reading checklist, not a skip list.

An explicit user requirement to spawn scouts is different from parallelism chosen as the agent's own optimization. When that requirement fails because the host cannot delegate, the parent reports the blocker and asks whether to proceed sequentially, retry later, adjust, or stop before dependent work continues, unless the user already authorized the fallback.

A partially delegated run that loses a worker mid-flight continues sequentially for the remaining roles and records the mix in the delivery when delegation was the agent's own optimization. When the user explicitly required scouts, the same worker loss follows the explicit-requirement gate above.
