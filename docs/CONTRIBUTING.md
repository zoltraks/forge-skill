# Contributing

## Purpose

> **Scope:** How to report issues and propose changes to forge-skill

> **Key items:** issue reporting, development setup, pull-request rules, AI policy

## Issues

Report bugs and proposals through the repository's issue tracker.
Include what you asked, what happened, what you expected, and whether a generated skill or Forge's own files misbehaved - those follow different fix paths.

## Setup

No build step and no dependencies beyond Python 3.10+.
Edit documents per `docs/STYLE.md`, run the suite in `docs/MAINTENANCE.md`, and propose a commit message per the Commit Messages section.

## Commit Messages

Follow explicit instructions for the target repository, project, or skill first, then inspect up to twenty recent subjects with `git log -20 --format=%s` and inherit the local convention.

Where neither overrides the default, write the message in English and keep the subject short, ideally one sentence.

A single-sentence message has no trailing period.

When the commit includes a version update, start the subject with `Version <version>`.

When the message has more than one sentence, end every sentence with a period.

Put longer detail in the body, separated from the subject by one blank line.

Use no type prefixes (`feat:`, `fix:`, `docs:`, `chore:`), no author lines, sign-offs, AI attribution, co-author trailers, or other metadata trailers, and no trailing newline.

## Pull Requests

- One coherent change set per pull request.
- Follow the registration contract in `docs/MAINTENANCE.md` - router, README tree, Contents tables, and evals move together.
- The full validation suite must pass or name what was skipped and why.
- Version bumps follow `docs/VERSIONING.md` - one patch per change set.

## AI-Assisted Changes

Agent-assisted changes are welcome under the same rules: style compliance, registration completeness, honest validation reporting, and anonymized examples.
The proposing human owns the diff.
