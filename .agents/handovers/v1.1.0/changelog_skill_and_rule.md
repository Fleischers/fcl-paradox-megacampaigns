# Handover: Claude Rule & Skill for Per-Mod `CHANGELOG.md` Maintenance (`v1.1.0`)

## Goal
Ensure that every agent working in `fcl-paradox-megacampaigns` consistently updates the relevant mod's `CHANGELOG.md` whenever gameplay, content, localization, asset, or bugfix changes are made across our CK3 mods:
- `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/CHANGELOG.md`
- `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/CHANGELOG.md`
- `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/CHANGELOG.md`

---

## Why Both an Always-On Rule AND a Skill Are Recommended

1. **Always-On Rule (`CLAUDE.md` + `.claude/rules/mod-changelog.md`):**
   - Skills in `.claude/skills/` are loaded *on demand* when an agent recognizes a matching specialized task. If a user simply says *"buff Caliphate piety by +0.5"*, an agent might make the 1-line edit and forget to load a changelog skill.
   - Putting a concise, mandatory rule in root `CLAUDE.md` (and `.claude/rules/mod-changelog.md`) guarantees the rule is **always in context** for every session and every agent.
2. **Dedicated Skill (`.claude/skills/mod-changelog-and-versioning.md`):**
   - Provides the detailed conventions for formatting changelog entries, cutting a new version (`v1.1.0` → `v1.1.1` / `v1.2.0`), syncing `version="..."` across inner `descriptor.mod` and outer `.mod` files, running pre-upload BOM/brace checks, and generating concise Steam Workshop release notes.

---

## Proposed Design & Rules

### 1. Trigger Scope
- **Must update `CHANGELOG.md`:** Any commit/task that modifies gameplay scripts (`common/`, `events/`, `history/`, `map_data/`), UI/icons (`gfx/`, `gui/`), localization (`localization/`), or mod metadata (`descriptor.mod`) inside `FCL1_core-export`, `FCL1_bloodlines`, or `FCL1_rise-of-islam`.
- **Multi-mod edits:** Update `CHANGELOG.md` in **each** touched mod independently, describing only the changes belonging to that mod.
- **Skip `CHANGELOG.md`:** Purely internal workspace docs (`.claude/handovers/`, `.claude/skills/`, `EVENTS.md`) or read-only audits that do not change mod files.

### 2. Entry Format & Versioning Convention
Keep entries concise, player/admin-readable, and grouped under the current active version header (matching `version="..."` in that mod's `descriptor.mod`, or `## [Unreleased]` if a new version bump hasn't been opened yet):

```markdown
# <Mod Folder Name> changes

## v1.1.0

### Added
- ...

### Changed
- ...

### Fixed
- ...

## v1.0.6

- Initial mod upload to Steam Workshop
```

### 3. Version-Bump Checklist (in the Skill)
When asked to bump a mod version (e.g. `1.1.0` → `1.1.1`) or prepare a Steam Workshop upload:
1. Promote/finalize the `## vX.Y.Z` section in `<mod>/CHANGELOG.md`.
2. Update `version="X.Y.Z"` in `<mod>/descriptor.mod` (ensure no local `path=` line is inside `descriptor.mod`, and `remote_file_id` is preserved).
3. Update `version="X.Y.Z"` in `Documents/Paradox Interactive/Crusader Kings III/mod/<mod>.mod` if accessible, or remind the user if sandboxed.
4. Run UTF-8 BOM, NBSP (`\u00a0`), and brace-balance checks across modified `.txt` and `.yml` files.

---

## Implementation Plan for Separate Agent

1. Inspect existing `.claude/skills/*.md` (`ck3-bloodlines.md`, `ck3-de-jure-title-hierarchy.md`, `restore-converted-cultures.md`) and existing `CHANGELOG.md` files in `FCL1_core-export`, `FCL1_bloodlines`, and `FCL1_rise-of-islam` to match repository style.
2. Create or update root `CLAUDE.md` (and `.claude/rules/mod-changelog.md`) with the concise always-on rule requiring per-mod `CHANGELOG.md` updates whenever files under `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_*/` are modified.
3. Create `.claude/skills/mod-changelog-and-versioning.md` with YAML frontmatter (`name`, `description`) and step-by-step instructions for changelog updates, version bumps, descriptor hygiene, and Steam Workshop patch-note generation.
4. Backfill any missing `v1.1.0` bullets in `FCL1_core-export/CHANGELOG.md`, `FCL1_bloodlines/CHANGELOG.md`, and `FCL1_rise-of-islam/CHANGELOG.md` based on `git log v1.0.6..HEAD` (commit `1f10cf9..HEAD`) so all three changelogs start clean and accurate!

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v1.1.0/changelog_skill_and_rule.md` and inspect `.claude/skills/` plus the three `CHANGELOG.md` files under `campaign-2026-07-12-the-first/game-2-ck3/mod/`.

Execute the Implementation Plan in the handover:
1. Add the always-on per-mod `CHANGELOG.md` maintenance rule to `CLAUDE.md` and `.claude/rules/mod-changelog.md`.
2. Create the `.claude/skills/mod-changelog-and-versioning.md` skill covering changelog formatting, multi-mod edits, version bumping across `descriptor.mod` / `.mod`, and pre-upload BOM/brace checks.
3. Audit `git log 1f10cf9..HEAD` and bring `FCL1_core-export/CHANGELOG.md`, `FCL1_bloodlines/CHANGELOG.md`, and `FCL1_rise-of-islam/CHANGELOG.md` up to date under `## v1.1.0`.
```
