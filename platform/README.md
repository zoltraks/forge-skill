# Platform Install Notes

## Purpose

> **Scope:** Verified host-placement notes for the `forge-skill` skill package

> **Key items:** `.agents/skills` layout, Antigravity scan depth, Kilo compatibility

This file records only host mechanics verified during generation.
It is install guidance, not executable configuration.

## `.agents/skills` Layout

For a project using the cross-tool layout, copy the whole skill package so `SKILL.md` sits at this path:

```text
<project>/.agents/skills/forge-skill/SKILL.md
```

Keep `forge-skill` as a direct child of `skills/`.
Antigravity scans each customization folder one level deep, so a skill nested below another folder is skipped unless a discovery manifest names it.
Antigravity also accepts a versioned package layout, while this note uses the direct unversioned layout.

## Host Notes

| Host        | Verified note                                                                                                                 |
|-------------|-------------------------------------------------------------------------------------------------------------------------------|
| Antigravity | Workspace skills use `.agents/skills/<name>/SKILL.md` or `.agents/skills/<package>/<version>/SKILL.md`                        |
| Kilo Code   | The CLI supports `.agents/skills/` for compatibility, and its own skills source is `.kilo/skills/` or the config `skills` key |

These notes do not convert the package into a host-specific rule or configuration format.
The canonical `SKILL.md` package remains the source of truth.
Installation into a consuming project is a user-side placement step.
