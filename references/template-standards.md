# Template Standards

## Purpose

> **Scope:** The shared pattern generated skills use to support published-standard documents.
>
> **Key items:** template standard, property ownership, registration convention,
> detection signature, conversion hooks, adding a standard.

A template standard is a document family whose section skeleton a published standard fixes.

Phase 2 loads this file on that evidence - a recurring skeleton,
kind declarations or attribution lines naming one standard,
or a request naming a public standard such as arc42.

## The Five Properties

A template standard carries five defining properties, each owned in exactly one place:

- a fixed canonical section set - the standard's names and order, verbatim in every document
- a canonical vocabulary - the section names are declared vocabulary in the type file
- a detection signature - the cues identifying an existing document as the standard's kind
- evaluation criteria - mechanical checks plus evaluative dimensions for the standard's role
- conversion hooks - the declarations a conversion run reads to map material into the skeleton

The type file owns the skeleton, declarations, detection signature, and mechanical checklist,
the knowledge reference owns the guidance digest, forms, language tables, and mapping hints.

## Registration Convention

A standard registers on every surface a document kind or a procedure touches - surfaces are roles,
not fixed filenames, and the resolved layout profile decides the paths.

| Surface                            | What the standard adds                                    |
|------------------------------------|-----------------------------------------------------------|
| Type file (per standard)           | Skeleton, declarations, detection signature, checklist    |
| Knowledge reference (per standard) | Digest, forms, language tables, mapping hints             |
| Skill router                       | Description wording, trigger keywords, route-table rows   |
| Type index                         | Index row for the type file                               |
| Review baselines                   | Role block carrying evaluative dimensions                 |
| Detection procedure                | Menu candidate and the cascade slot the match occupies    |
| Regression evals                   | Entries for routing, detection precedence, conversion     |
| Exhibits                           | Optional anonymized produced-shape exhibit plus index row |
| Validator manifest                 | Required-file entries for every shipped file              |

Registration completes only when every surface carries the standard, and housekeeping verifies it.

## Detection Signature

A detection signature is the cue set a type file declares for identifying documents of its kind.

The signal order is fixed:

1. the kind declaration - an explicit subtitle or line naming the standard resolves the type
2. the metadata rows - the information-table row set the standard declares its documents carry
3. the canonical names - the standard's section names matched as headings in every language table
4. the attribution cue - a row or line crediting the standard the document is based on

Each standard declares its own match threshold - a count of matched names, a single strong cue,
or a declared combination.

The match runs as one generic cascade step after the metadata-row check and before the generic
fallback, reading each registered standard's declared signature.

Detection is reported to the requester as a proposal, never a silent assumption,
and a sub-threshold document still resolves through the remaining cascade steps.

## Conversion Hooks

A convertible standard declares the two hooks the conversion procedure reads.

The host skeleton is the type file's skeleton table - the produced document's sections in order.

The mapping hints live in the standard's knowledge reference - what feeds each skeleton section.

Gap reports are uniform across standards - each skeleton section reports filled, partial,
or unfilled, an unfilled section ships as a declared placeholder and is never fabricated,
and dropped source units are listed with their reasons.

Target resolution reuses the document-type question surface for convertible standards - the menu
asks only when two or more are registered, and a single standard auto-resolves.

## Adding A Standard

A skill gains a standard by copying the pattern, not by redesigning it:

1. Author the type file - the skeleton in canonical order, the declarations the standard needs,
   the detection-signature block, and the checklist owning mechanical conformance.
2. Author the knowledge reference - the digest, the forms, the language tables, the mapping hints,
   and a licensing note where one is required.
3. Register the standard on every surface the convention table enumerates,
   including the menu candidate and the review-baselines role block.
4. Add the regression evals - routing, detection precedence, and conversion.
5. Ship the optional anonymized exhibit where a produced document exists to anonymize.
6. Extend the validator's required-file manifest with the new shipped files.
