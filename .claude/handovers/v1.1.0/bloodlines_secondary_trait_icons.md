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
   - CK3 `1.19` logs `[pdx_gui_glow.cpp:315]: Only B8G8R8A8_UNORM support so far` on block-compressed (BC3/DXT5/BC7) trait icons.
   - *(Note: The 12 existing primary `.dds` icons and all `00_bloodlines.txt` CK3 1.19 syntax/modifier fixes have already been applied!)*
   - Export all **11 new secondary `.dds` files** uncompressed as **`B8G8R8A8_UNORM` (`A8R8G8B8`, 32-bit BGRA, 128-byte DDS header + `256*256*4 = 262,144` bytes = `262,272` bytes total)**.
3. **Script Wiring & Changelog:**
   - In `common/traits/00_bloodlines.txt`, add `icon = <trait_id>.dds` to each of the 11 regional secondary traits (do **not** prepend `gfx/interface/icons/traits/`; CK3 adds that directory automatically).
   - Keep `00_bloodlines.txt` encoded as **UTF-8 with BOM**, ASCII spaces only, balanced braces `{}`, and add an entry under `## v1.1.0` in `FCL1_bloodlines/CHANGELOG.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v1.1.0/bloodlines_secondary_trait_icons.md` and `.claude/skills/ck3-bloodlines.md` first.

I am supplying icons for the 11 regional secondary bloodline traits in `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines`:
- [PASTE ICON SOURCE PATHS OR ATTACHMENTS HERE]

Tasks:
1. Convert/process all 11 secondary icons to `256x256` RGBA with a `12px` transparent perimeter, saving both `<trait_id>.png` and **uncompressed `B8G8R8A8_UNORM` `<trait_id>.dds` (`262,272` bytes)** in `FCL1_bloodlines/gfx/interface/icons/traits/`.
2. Wire `icon = <trait_id>.dds` on all 11 regional `*_secondary` traits in `FCL1_bloodlines/common/traits/00_bloodlines.txt`.
3. Verify UTF-8 with BOM and balanced braces `{}` on `00_bloodlines.txt`, and update `FCL1_bloodlines/CHANGELOG.md`.
```
