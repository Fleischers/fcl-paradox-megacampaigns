# Handover: Post-`v1.1.0` Pre-Release Audit Fixes

## Context
During the pre-release audit of `v1.1.0` across the three CK3 mods under `campaign-2026-07-12-the-first/game-2-ck3/mod/` (`FCL1_core-export`, `FCL1_bloodlines`, `FCL1_rise-of-islam`), 5 issues and minor `CHANGELOG.md` omissions were identified. Item `#1` (`fcl1_caliphate_vassalize_cb`) was hotfixed prior to `v1.1.0` upload; the remaining 4 items are documented below for the follow-up patch.

---

## 1. Add Missing Localization for Moved Hellenic Holy Sites (`FCL1_core-export`)

### Problem
`FCL1_core-export/common/religion/holy_site_types/all_holy_sites.txt` (lines `3509`–`3524`) and `FCL1_core-export/common/religion/religion_types/IRtoCK3_all_religions.txt` (lines `5252`–`5253`) added `IRtoCK3_b_nih_hellenic_pagan` (`county = c_nih`, `barony = b_nih`) and `IRtoCK3_b_provence_hellenic_pagan` (`county = c_provence`, `barony = b_marseille`), but no `holy_site_<id>_name` or `holy_site_<id>_effect_name` localization keys were added anywhere in `FCL1_core-export/localization/`. Both sites show raw unlocalized keys on the Hellenic faith UI.

### Fix
Create (or append to, if already created by `move_player_holy_sites.md`) `FCL1_core-export/localization/replace/english/fcl1_holy_sites_l_english.yml` (**saved as UTF-8 with BOM `EF BB BF`**):
```yaml
l_english:
 holy_site_IRtoCK3_b_nih_hellenic_pagan_name:0 "$b_nih$"
 holy_site_IRtoCK3_b_nih_hellenic_pagan_effect_name:0 "From [holy_site|E] #weak ($holy_site_IRtoCK3_b_nih_hellenic_pagan_name$)#!"
 holy_site_IRtoCK3_b_provence_hellenic_pagan_name:0 "$b_marseille$"
 holy_site_IRtoCK3_b_provence_hellenic_pagan_effect_name:0 "From [holy_site|E] #weak ($holy_site_IRtoCK3_b_provence_hellenic_pagan_name$)#!"
```
Optionally also add `name = holy_site_IRtoCK3_b_nih_hellenic_pagan_effect_name` and `name = holy_site_IRtoCK3_b_provence_hellenic_pagan_effect_name` inside their `character_modifier` blocks in `all_holy_sites.txt`.

---

## 2. Fix `punic_iberian` `clothing_gfx` Ordering Warning in `error.log` (`FCL1_core-export`)

### Problem
CK3 `error.log` reports:
```text
[culture_template.cpp:317]: Gfx culture byzantine_clothing_gfx in punic_iberian doesn't match existing sequence in daco_getian
```
In `FCL1_core-export/common/culture/cultures/heritage_punic_iberian.txt` line `16`:
```pdx
clothing_gfx = { byzantine_clothing_gfx iberian_christian_clothing_gfx western_clothing_gfx mena_clothing_gfx }
```
`byzantine_clothing_gfx` precedes `western_clothing_gfx` here, conflicting with CK3's global `clothing_gfx` ordering graph established by `daco_getian` (`western_clothing_gfx` before `byzantine_clothing_gfx`).

### Fix
In `FCL1_core-export/common/culture/cultures/heritage_punic_iberian.txt` line `16`, remove `byzantine_clothing_gfx` (or order consistently):
```pdx
clothing_gfx = { iberian_christian_clothing_gfx western_clothing_gfx mena_clothing_gfx }
```

---

## 3. Restore UTF-8 BOM (`EF BB BF`) on 5 `.txt` Script Files

### Problem
CK3 `error.log` logs `lexer.cpp:306` missing UTF-8 BOM warnings on 5 `.txt` files:
1. `FCL1_bloodlines/common/on_action/IRToCK3_game_start.txt`
2. `FCL1_core-export/common/scripted_effects/irtock3_scripted_effects.txt`
3. `FCL1_core-export/common/decisions/fcl1_custom_culture_decisions.txt`
4. `FCL1_core-export/common/culture/cultures/fcl1_custom_cultures.txt`
5. `FCL1_core-export/common/culture/cultures/heritage_punic_iberian.txt`

### Fix
Re-save all 5 files (plus any `.txt` or `.yml` file touched during this session) with UTF-8 BOM (`EF BB BF`) and verify the first 3 bytes are `239, 187, 191`:
```powershell
$utf8Bom = New-Object System.Text.UTF8Encoding($true)
foreach ($p in $paths) {
    $full = (Resolve-Path -LiteralPath $p).Path
    $text = [System.IO.File]::ReadAllText($full, [System.Text.Encoding]::UTF8)
    if ($text.Length -gt 0 -and [int][char]$text[0] -eq 0xFEFF) { $text = $text.Substring(1) }
    [System.IO.File]::WriteAllText($full, $text, $utf8Bom)
}
```

---

## 4. Minor Packaging & Documentation Cleanup

1. **Unused `.png` previews in `FCL1_bloodlines`:**
   - `FCL1_bloodlines/gfx/interface/icons/traits/*_secondary.png` (11 files, ~1.3 MB) are unused by CK3 (which loads `*_secondary.dds`). Ask the user whether to delete them from the mod folder or move them to a non-shipped docs/assets folder outside the mod root.
2. **Stale `1100` timeline references in `FCL1_rise-of-islam/README.md`:**
   - Update remaining mentions of year `1100` / `1200` in `FCL1_rise-of-islam/README.md` to match the `1000` third wave / Consolidation phase and `1050` situation end date.
3. **Backfill `v1.1.0` `CHANGELOG.md` omissions & follow `CLAUDE.md` Versioning Rules:**
   - Format `FCL1_bloodlines/CHANGELOG.md` and `FCL1_core-export/CHANGELOG.md` under `### Added` / `### Changed` / `### Fixed` and backfill missing `v1.1.0` entries (`Greater Armenia` & `Dacia` bookmarks, 6 custom cultures, `Integrate Dacian and Getian Lands` decision, `Blood of the Prophet (Descendant)` `+50` Different Culture / Different Faith Opinion).
   - Record all new post-`v1.1.0` fixes under the next version heading (e.g. `## v1.1.1` or as specified by the user) in each touched mod's `CHANGELOG.md` per `.claude/rules/mod-changelog.md`.
