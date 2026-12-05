# Handover: FCL1 Bloodlines — Secondary Trait Icons & CK3 1.19 Trait Fixes (`v1.1.0`)

## Context
`FCL1_bloodlines` (`campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines`) defines 11 regional primary bloodline traits, `blood_of_the_winner`, `blood_of_muhammad`, `blood_of_muhammad_secondary`, and **11 regional secondary bloodline traits** in `common/traits/00_bloodlines.txt`.

Currently, none of the 11 regional `*_secondary` traits specify an `icon = ...` entry, and no `*_secondary.dds` files exist in `gfx/interface/icons/traits/`. In addition, a live CK3 `1.19.0.6` launch revealed engine errors in `error.log` on `00_bloodlines.txt` and on the `.dds` pixel format of existing trait icons.

---

## 1. The 11 Secondary Traits Needing Icons

Target directory for icons:
`campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/gfx/interface/icons/traits/`

| # | Trait ID (`00_bloodlines.txt`) | Localized Name (`bloodlines_l_english.yml`) | Expected DDS Filename |
| :--- | :--- | :--- | :--- |
| 1 | `blood_of_albion_secondary` | Ocean's Legacy | `blood_of_albion_secondary.dds` |
| 2 | `blood_of_greater_iberia_secondary` | Legacy of Greater Iberia | `blood_of_greater_iberia_secondary.dds` |
| 3 | `blood_of_tuscia_secondary` | Fortified Cities of Tuscia | `blood_of_tuscia_secondary.dds` |
| 4 | `blood_of_belgia_secondary` | Heartland of Belgia | `blood_of_belgia_secondary.dds` |
| 5 | `blood_of_dacia_secondary` | Legions of Dacia | `blood_of_dacia_secondary.dds` |
| 6 | `blood_of_scythia_secondary` | Spirit of the Steppe | `blood_of_scythia_secondary.dds` |
| 7 | `blood_of_numidia_secondary` | Shadows of Numidia | `blood_of_numidia_secondary.dds` |
| 8 | `blood_of_macedon_secondary` | Hellenistic Legacy | `blood_of_macedon_secondary.dds` |
| 9 | `blood_of_israel_secondary` | Resilience of Israel | `blood_of_israel_secondary.dds` |
| 10 | `blood_of_germania_secondary` | Warden of the Forests | `blood_of_germania_secondary.dds` |
| 11 | `blood_of_armenia_secondary` | Highland Bastion | `blood_of_armenia_secondary.dds` |

*(Note: `blood_of_muhammad_secondary` already uses vanilla's `icon = blood_of_prophet.dds`.)*

---

## 2. Image & DDS Technical Requirements (Important!)

1. **Canvas & Padding (per `.claude/skills/ck3-bloodlines.md`):**
   - `256x256` RGBA canvas with a `12px` transparent perimeter (`3px` at `64x64` UI scale), plus a matching `.png` preview alongside each `.dds`.
2. **CRITICAL DDS Pixel Format (`B8G8R8A8_UNORM`):**
   - CK3 `1.19` logs the following error on compressed (BC3/DXT5/BC7) trait icons:
     `[pdx_gui_glow.cpp:315]: Only B8G8R8A8_UNORM support so far. Texture file : gfx/interface/icons/traits/blood_of_*.dds`
   - Export all 11 new secondary `.dds` files **uncompressed as `B8G8R8A8_UNORM` (32-bit BGRA / ARGB8, no block compression)**.
   - **Bonus cleanup:** Re-export the existing 12 primary `.dds` files in `gfx/interface/icons/traits/` from their `.png` counterparts into `B8G8R8A8_UNORM` DDS as well so all `pdx_gui_glow.cpp` errors disappear!
3. **Script Wiring:**
   - In `common/traits/00_bloodlines.txt`, add `icon = <trait_id>.dds` to each of the 11 regional secondary traits (do **not** prepend `gfx/interface/icons/traits/`; CK3 adds that directory automatically).

---

## 3. Additional `00_bloodlines.txt` & Localization Fixes Found in `error.log`

While editing `FCL1_bloodlines`, fix these confirmed CK3 `1.19.0.6` engine errors too:
1. **Replace deprecated `type = fame` and invalid `shown_in_history = yes` on all 25 traits:**
   - `error.log` reports `Unexpected token: type` and `Unexpected token: shown_in_history` on every trait in `00_bloodlines.txt`.
   - Replace `type = fame` with `category = fame` and remove `shown_in_history = yes` across all 25 traits.
2. **Fix 2 outdated pre-1.13 scheme modifiers in `00_bloodlines.txt`:**
   - `blood_of_numidia_secondary` (line 277): `hostile_scheme_power_add = 5` throws `Unexpected token: hostile_scheme_power_add`. Replace with a valid CK3 1.19 character modifier such as `owned_hostile_scheme_success_chance_add = 5` (or `hostile_scheme_phase_duration_add = minor_scheme_phase_duration_bonus_value`).
   - `blood_of_israel_secondary` (line 305): `scheme_resistance = 5` throws `Modifier type 'scheme_resistance' cannot be used in a 'character' modifier`. Replace with `enemy_hostile_scheme_success_chance_add = -5` (or `enemy_hostile_scheme_phase_duration_add = minor_scheme_phase_duration_malus_value`).
3. **Sync Localization (`localization/english/bloodlines_l_english.yml`):**
   - Update `trait_blood_of_muhammad_secondary_desc` (and `README.md` if needed) to reflect the `v1.1.0` buffs (`different_culture_opinion = 50`, `different_faith_opinion = 50`, plus `+1000%` Development Growth in counties directly held by the Caliphate holder) and `blood_of_muhammad` (`direct_vassal_opinion = 30`).
4. **Encoding & Changelog:**
   - Keep `00_bloodlines.txt` and `bloodlines_l_english.yml` encoded as **UTF-8 with BOM**, ASCII spaces only, balanced braces `{}`.
   - Record all changes under `## v1.1.0` in `FCL1_bloodlines/CHANGELOG.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v1.1.0/bloodlines_secondary_trait_icons.md` and `.claude/skills/ck3-bloodlines.md` first.

I am supplying icons for the 11 regional secondary bloodline traits in `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines`:
- [PASTE ICON SOURCE PATHS OR ATTACHMENTS HERE]

Tasks:
1. Convert/process all 11 secondary icons to `256x256` RGBA with a `12px` transparent perimeter, saving both `<trait_id>.png` and **uncompressed `B8G8R8A8_UNORM` `<trait_id>.dds`** in `FCL1_bloodlines/gfx/interface/icons/traits/`.
2. Also re-save the existing 12 primary `blood_of_*.dds` files from their `.png` sources into uncompressed `B8G8R8A8_UNORM` `.dds` to eliminate CK3's `pdx_gui_glow.cpp` errors.
3. Wire `icon = <trait_id>.dds` on all 11 regional `*_secondary` traits in `FCL1_bloodlines/common/traits/00_bloodlines.txt`.
4. Fix the CK3 1.19 `error.log` issues in `00_bloodlines.txt` and `bloodlines_l_english.yml` listed in Section 3 of the handover (`category = fame`, remove `shown_in_history`, replace invalid `hostile_scheme_power_add` and `scheme_resistance` modifiers, sync Muhammad trait localization).
5. Verify UTF-8 with BOM and balanced braces `{}` on all `.txt` and `.yml` files, and update `FCL1_bloodlines/CHANGELOG.md`.
```
