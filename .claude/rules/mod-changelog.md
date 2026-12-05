# Mod changelog

## Mod changelog rule (always on)

Whenever you modify any file under `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/`, `FCL1_bloodlines/` or `FCL1_rise-of-islam/` (`common/`, `events/`, `history/`, `map_data/`, `gfx/`, `gui/`, `localization/`, `descriptor.mod`), you MUST update that mod's `CHANGELOG.md` in the same task.

- Multi-mod edits: update each touched mod's `CHANGELOG.md` independently, describing only that mod's changes.
- Add concise, player/admin-readable bullets under the header matching `version="..."` in that mod's `descriptor.mod` (or `## [Unreleased]` if no version is open), grouped as `### Added` / `### Changed` / `### Fixed`.
- Skip for internal docs only (`.claude/handovers/`, `.claude/skills/`, `EVENTS.md`) and read-only audits.
- When asked to introduce a new version, check the `version="..."` line in the `descriptor.mod` of each affected mod, and bump only those mods.
- For version bumps, Workshop uploads or release notes, load the `mod-changelog-and-versioning` skill (`.claude/skills/mod-changelog-and-versioning.md`).
