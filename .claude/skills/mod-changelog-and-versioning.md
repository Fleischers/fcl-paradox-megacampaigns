---
name: mod-changelog-and-versioning
description: Maintain per-mod CHANGELOG.md files, bump versions across descriptor.mod and the outer .mod, run pre-upload BOM/NBSP/brace checks, and write Steam Workshop release notes for the FCL1 CK3 mods.
---

# Mod changelog and versioning

Mods (under `campaign-2026-07-12-the-first/game-2-ck3/mod/`): `FCL1_core-export`, `FCL1_bloodlines`, `FCL1_rise-of-islam`.

## Updating a changelog

1. Identify which mods your changes touched; edit each mod's `CHANGELOG.md` separately.
2. Use the section `## vX.Y.Z` matching `version="..."` in that mod's `descriptor.mod`, or `## [Unreleased]` if none is open. Newest version first.
3. Group bullets under `### Added`, `### Changed`, `### Fixed`; omit empty groups.
4. Bullets are short and player/admin-readable; use backticks for ids/files. Describe the effect, not the commit.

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

Skip the changelog for internal docs (`.claude/handovers/`, `.claude/skills/`, `EVENTS.md`) and read-only audits.

## Version bump checklist (e.g. 1.1.0 -> 1.1.1)

0. Determine which mods are affected and bump only those (each mod is versioned independently):
   - Find changes since the last version bump or tag: `git diff --name-only <last-bump-or-tag>..HEAD -- campaign-2026-07-12-the-first/game-2-ck3/mod` plus `git status --short`, and note which `FCL1_*` folders contain changes (ignore `CHANGELOG.md`-only changes).
   - For each affected mod, read the `version="..."` line in `<mod>/descriptor.mod` and its top `CHANGELOG.md` header, and report current -> new version before editing.
   - If the user gave no explicit version, ask or propose one: patch (`X.Y.Z+1`) for fixes, minor (`X.Y+1.0`) for new content or features.
   - Leave untouched mods' `descriptor.mod` and `CHANGELOG.md` alone, even if other mods are bumped.
1. Finalize/promote the `## vX.Y.Z` section in `<mod>/CHANGELOG.md` (rename `[Unreleased]`).
2. Set `version="X.Y.Z"` in `<mod>/descriptor.mod`. It must NOT contain a local `path=` line; preserve `remote_file_id`.
3. **Mandatory external launcher sync:** Update `version="X.Y.Z"` in `$env:USERPROFILE\Documents\Paradox Interactive\Crusader Kings III\mod\<mod>.mod` (`FCL1_core-export.mod`, `FCL1_bloodlines.mod`, or `FCL1_rise-of-islam.mod`)—Paradox Launcher reads the version shown in its Steam Workshop upload dialog from this external `.mod` file, not only `<mod>/descriptor.mod`.
   - Use line-anchored replacement (`(?m)^version="[^"]+"`) so `supported_version="1.19.0.6"`, `path="..."`, and `remote_file_id="..."` are never overwritten:
   ```powershell
   $p = "$env:USERPROFILE\Documents\Paradox Interactive\Crusader Kings III\mod\<mod>.mod"
   $t = [IO.File]::ReadAllText($p, [Text.Encoding]::UTF8) -replace '(?m)^version="[^"]+"', 'version="X.Y.Z"'
   [IO.File]::WriteAllText($p, $t, (New-Object System.Text.UTF8Encoding($false)))
   ```
   - If the external Documents folder is inaccessible in the current environment, explicitly remind the user to update `<mod>.mod` there.
4. Run checks on modified `.txt` and `.yml` files:
   - `.yml` and Rise of Islam scripts keep a UTF-8 BOM (`EF BB BF`).
   - No NBSP (`\u00a0`) characters.
   - `{` and `}` counts balance per script file.

```powershell
Get-ChildItem <mod> -Recurse -Include *.txt,*.yml | ForEach-Object {
  $b=[IO.File]::ReadAllBytes($_.FullName); $t=[Text.Encoding]::UTF8.GetString($b)
  [pscustomobject]@{File=$_.FullName; BOM=($b.Length -ge 3 -and $b[0] -eq 0xEF -and $b[1] -eq 0xBB -and $b[2] -eq 0xBF);
    NBSP=$t.Contains([string][char]0xA0); Braces=(($t.ToCharArray()|?{$_ -eq '{'}).Count - ($t.ToCharArray()|?{$_ -eq '}'}).Count)}
} | Where-Object { -not $_.BOM -or $_.NBSP -or $_.Braces -ne 0 }
```

## Steam Workshop release notes

Copy the version's bullets from `CHANGELOG.md`, condense to 3-8 lines in Steam BBCode (`[h3]vX.Y.Z[/h3][list][*]...[/list]`), one block per mod.
