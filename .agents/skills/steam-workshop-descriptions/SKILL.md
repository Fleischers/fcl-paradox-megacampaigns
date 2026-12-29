---
name: steam-workshop-descriptions
description: Generate Steam Workshop page text (BBCode) for FCL1 mods that changed. Produces two texts per changed mod - a changes text and a general description text - each starting with the version line.
---

# Steam Workshop descriptions for FCL1 mods

Use when the user asks for Steam workshop text/descriptions. Mods live in `campaign-2026-07-12-the-first/game-2-ck3/mod/` (`FCL1_core-export`, `FCL1_bloodlines`, `FCL1_rise-of-islam`).

## Which mods

- A mod is "changed" if its folder has commits or edits in the current release/branch that are not yet reflected in the last published version (check `git diff origin/main --stat -- <mod folder>` or `git log`), or the user names it.
- Skip unchanged mods. Always state which mods you skipped.

## Output: exactly 2 texts per changed mod

Each is a separate fenced code block, labelled with the mod name, **Text 1: Changes** and **Text 2: Description**. Steam BBCode only (no Markdown).

1. **Changes text**
   - First line: `[b]Version X.Y.Z[/b]` using `version=` from the mod's `descriptor.mod`.
   - Then `[h2]Added[/h2]`, `[h2]Changed[/h2]`, `[h2]Fixed[/h2]` with `[list][*] ...[/list]`, omitting empty sections.
   - Source: the newest section of the mod's `CHANGELOG.md`. Rewrite for players: plain language, no script identifiers/file paths/keys, keep concrete numbers.
   - Also include notable changes in the branch that are missing from CHANGELOG.md, and tell the user the changelog is missing them.
2. **Description text**
   - First line: `[b]Version X.Y.Z[/b]` (same version).
   - `[h1]Mod name[/h1]`, one-paragraph summary, `[h2]Features[/h2]` list, `[h2]Requirements[/h2]` list from `dependencies` in `descriptor.mod`.
   - Source: the mod's `README.md` if present, else CHANGELOG + descriptor; do not invent features.

## Discord message (always include)

After the Steam texts, add one more code block: a single Discord message summarising the changes of **all changed mods combined**.
- Discord Markdown (`**bold**`, `-` bullets), under 2000 characters.
- First line: `**Update:**` followed by each mod with its version, e.g. `Rise of Islam 1.3.0, Core Export 1.2.1`.
- Short bullets grouped by mod, player-facing wording, no identifiers.

## Checks before answering

- Descriptor version == top CHANGELOG version for each mod (see `mod-changelog-and-versioning.md`); report mismatches.
- Do not write files unless asked; reply with the texts directly.
- Keep it concise; mention any text where content was inferred (e.g. no README).

## BBCode cheat sheet

`[b]`, `[i]`, `[u]`, `[h1]`-`[h3]`, `[list][*]`, `[url=...]`, `[code]`, `[quote]`, `[hr][/hr]`.
