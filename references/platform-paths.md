# Platform Paths

## Purpose

> **Scope:** The skill and rule locations an inventory scans across agent platforms, and the per-platform semantics a cleanup must respect

> **Key items:** platform roots table, discovery rules, precedence, portability

This file is the evidence `scripts/audit-skill.py --discover` encodes and the contract housekeeping respects when it touches copies outside the canonical project root.

Load it when a housekeeping run performs multi-root discovery, resolves a name collision, or archives a platform-specific copy.

## Platform Roots

| Platform    | Skill or rule roots                                                                                             |
|-------------|-----------------------------------------------------------------------------------------------------------------|
| Claude Code | enterprise/personal/project/nested/added `.claude/skills/<name>/`, plugin `<plugin>/skills/<name>/`             |
| Codex       | `.agents/skills/<name>/` upward to the repository root, `~/.agents/skills/<name>/`, `/etc/codex/skills/<name>/` |
| Cursor      | `.cursor/rules/` - `.mdc` rule files with frontmatter                                                           |
| Antigravity | `~/.gemini/antigravity/skills/<name>/`, `~/.gemini/config`                                                      |
| Kilo Code   | `.kilocode/rules/` - Markdown rule files                                                                        |
| Windsurf    | `.windsurf/skills/<name>/`                                                                                      |
| OpenCode    | `.opencode/skills/<name>/`                                                                                      |
| Pi          | Platform-specific - respect first-file-wins semantics                                                           |

Project-local roots outrank user-level roots for the same skill name.

`~` resolves to the current user's home directory at audit time - the scanner never writes there.

## Discovery Rules

Per-platform semantics that shape what an inventory may conclude:

- Claude Code reads project `.claude/skills/` directories in the start directory and its parents up to the repository root, while a nested `.claude/skills/` below the start directory loads when work enters that subtree or the directory is added with `/add-dir`.
- Claude Code also reads `.claude/skills/` in a directory passed with `--add-dir`, in the enterprise managed-settings root, and plugin skills under `<plugin>/skills/`.
- Codex scans `.agents/skills` in every directory from the working directory up to the repository root, `$HOME/.agents/skills`, and `/etc/codex/skills`, and follows symlinked skill folders to their targets.
- `~/.codex/skills` is not a Codex skill-discovery root in the current documentation - the scanner must not treat a copy there as host-reachable.
- Cursor `.mdc` and Kilo Markdown rule files inventory as rule artifacts, not `SKILL.md` packages - Kilo skill-package support sits outside this scanner's current root set and never makes a rule file count as a package.
- Antigravity uses YAML frontmatter on `SKILL.md` and rule files, and each rule carries a valid `trigger` - the 2026-12-26 discovery snapshot does not name `always_on` as an Antigravity value, so inventory never infers activation from that unverified value.
- OpenCode and Kilo Code prefer `~/.agents` before `~/.claude` when both exist.
- Pi applies first-file-wins - the earliest copy in its search order wins, and later same-name copies are unreachable, not alternatives.

The Codex facts were checked against https://learn.chatgpt.com/docs/build-skills.md on 2026-12-07, and the Claude Code facts were checked against https://code.claude.com/docs/en/skills.md on 2026-12-07.
The Antigravity boundary was checked against the customization-discovery snapshot retrieved on 2026-12-26, and the Kilo boundary against the AGENTS.md snapshot retrieved the same day.

`audit-skill.py --discover` remains conservative: it scans configured filesystem roots without following symlinks, because a link target can escape the approved scan boundary.
A skill hidden from that audit by a link is a blind spot, never proof that the host cannot load it.
The scanner also does not reimplement ancestor, enterprise, plugin, added-directory, or admin-system resolution, because those scopes depend on host or platform state outside a read-only filesystem inventory.

An inventory that ignores these rules misclassifies reachable copies and can break a platform's resolution even when the canonical skill is intact.

## Precedence

When the same skill name appears under several roots, precedence resolves in this order:

1. Project-local roots over user-level roots.
2. The platform's own documented load order, per the rules above.
3. When two roots remain tied, the collision is reported, not resolved - the human picks the canonical copy.

A name collision never resolves by silently deleting a copy.

## Portability

The Agent Skills `SKILL.md` format is the canonical source.

Platform-specific artifacts - `.mdc` files, Antigravity metadata fields, tool-specific trigger frontmatter - are generated or preserved as extensions, and unknown fields are ignored by other platforms.

Housekeeping preserves harmless platform extension fields verbatim and keeps the canonical skill fully functional without them.

## Boundaries

- Discovery is read-only.
- Roots are scanned, never created, and a platform the machine does not run is absent from the inventory.
- User-home scanning stays inside the listed roots - the audit never sweeps the home directory at large.
- A copy the inventory cannot parse is reported `invalid`, not assumed stale.
