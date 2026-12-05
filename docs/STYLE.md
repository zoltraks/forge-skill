# Style

## Purpose

> **Scope:** Prose, tables, headings, and encoding for this repository's documents

> **Key items:** document structure, sentence layout, logical lines, tables, characters, file encoding

These rules apply to every shipped file in this repository, and they are the contract `templates/` encodes for generated skills.

## Document Structure

- One H1 title (`#`) at the top of the file, concise and descriptive.
- A `## Purpose` section immediately after, using the blockquote `Scope:` / `Key items:` shape where the file is a rule file - a real blank line divides the two blocks, because consecutive `>` lines render as one merged line and a `>`-only separator row is the retired form.
- Main sections at H2 (`##`), subsections at H3 (`###`). No H4 or deeper.
- Headings use Title Case, carry no trailing punctuation, and no parenthesized qualifiers.
- Files over 300 lines carry a `## Contents` table right after the title block, anchored to real headings.

## Prose

- One sentence per paragraph - separate sentences with a blank line.
- A sentence may hold several clauses expressing one thought.
- Keep prose on unwrapped logical lines. Tables, code blocks, and frontmatter keep their own layout.
- Prefer a comma or a period between clauses. A spaced hyphen (` - `) marks an aside or a definitional separator, never a clause join.
- No semicolons in running prose.
- Straight ASCII quotes and apostrophes. No emoji unless a file's subject requires one.
- Mark missing information explicitly: `NOT SPECIFIED` or `TBD` - never invented content.

## Tables

- Align columns by source width, the delimiter row matches the header width.
- Keep cell text short, detail belongs in prose, not cells.

## Code Blocks

- Use fenced blocks with a language tag (`bash`, `json`, `text`, `markdown`).
- Commands are copyable as-is - no prompt characters, no line-continuation tricks.

## File Encoding

- UTF-8 without BOM, and an edited file keeps its existing encoding.
- Line endings stay as found. An edit keeps the file's existing line-ending sequence, a new file takes the sequence the neighboring files use in the working tree, and no tool converts line endings without an explicit request.
  Scripts read and write with `newline=""` so the sequence passes through untouched, and a file-writing tool that saves its own sequence is followed by a restore.
  `git ls-files --eol` verifies tracked files and a byte count verifies untracked ones before checks run - a shell `grep -c` for carriage returns can report false zeros.
  A shell in-place editor such as `sed -i` under Git for Windows can rewrite CRLF to LF silently, so a scripted Python edit with `newline=""` is the safe path for mechanical changes.
