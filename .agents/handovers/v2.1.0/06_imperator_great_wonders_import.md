# Handover 06: Import Imperator: Rome Great Wonders as CK3 Special Buildings (`v2.1.0`)

## Human Summary (Why We Want This Change)
In Imperator: Rome, players invested massive gold and decades building custom **Great Wonders** (like Dacia's *Tomb of Sveshtari* recorded in `EVENTS.md`) alongside ancient historical wonders (*Argead Palace*, *Colossus of Rhodes*, *Mausoleum of Halicarnassus*, *Tomb of Alexander*, etc.). Currently, `FCL1_core-export` has **zero** converted Imperator Great Wonders—only vanilla CK3 special buildings exist.

Extracting the actual completed Great Works from the final Imperator save and placing them as balanced CK3 **Special Buildings** (in their exact mapped provinces, including mid-campaign save-compatible placement!) will make the CK3 map visibly reflect the civilizations built in Game 1.

---

## 1. Verified Source Data & Exact Files

| Purpose | File Path | Verified Status |
|---|---|---|
| Final Imperator: Rome save | `campaign-2026-07-12-the-first/game-1-imperator-rome/save-games/FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome` | ZIP archive (`gamestate`, ~249 MB binary `SAV01...`). Confirmed **`417` `great_work`**, **`1,406` `gw_effect`**, and **`48` `wonder_`** occurrences—including `tomb_of_sveshtari_gw` (`gw_effect_sveshtari_tomb`, `gw_effect_tier_1`), `argead_palace`, `wonder_colossus` (`gw_effect_colossus`, `gw_effect_tier_4`), `wonder_giza`, `wonder_halicarnassus`, `wonder_tomb_of_alexander`, and custom `gw_<id>` monuments! |
| Existing CK3 province histories | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/history/provinces/*.txt` | Currently only has vanilla `special_building` / `special_building_slot` entries (e.g. `the_pyramids_01`, `etchmiadzin_cathedral`, `fairy_chimneys`). Must be checked for slot collisions! |
| CK3 title/province lookup | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/common/landed_titles/00_landed_titles.txt` | Maps `c_*` counties → `b_*` baronies → `province = <id>`. |
| Imperator campaign lore | `campaign-2026-07-12-the-first/game-1-imperator-rome/EVENTS.md` | Mentions player-built wonders (e.g. `L240`: Dacia's *Tomb of Sveshtari I* in Hetis / Crobyzoia). |
| Vanilla CK3 special buildings reference | `G:\SteamLibrary\steamapps\common\Crusader Kings III\game\common\buildings\00_special_buildings.txt` *(check local install path)* | Exact CK3 1.19 special building syntax, `type_icon`, `asset`, `province_modifier`, `county_modifier`, `character_modifier`. |

---

## 2. Extraction & Implementation Workflow

### Step 1: Extract All Completed Great Works from the Imperator Save
- Parse `FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome` (`gamestate`) using a melter if present locally or a Python binary scanner to list every Great Work entry:
  - Internal key / custom name (e.g., `tomb_of_sveshtari_gw`, `gw_528_0`, `argead_palace`, `wonder_colossus`, etc.)
  - Imperator province ID & owning country at save end
  - Building template/visual type (pyramid, palace, tower, mausoleum, statue, etc.)
  - Its 1–3 `gw_effect_*` effects and tiers (`gw_effect_tier_1`..`4`)
- Filter out:
  - Wonders already represented by vanilla CK3 special buildings in the same province (e.g., Giza → `the_pyramids_01`, Rome's Colosseum, Petra, etc.—check `FCL1_core-export/history/provinces/` to avoid duplicates!).
  - Unfinished/ruined wonders (unless the user wants a rebuildable "Ruined Ancient Wonder" special building slot—which is actually a cool option for tier-1/ancient ruins!).
- Map each selected Imperator province ID → exact CK3 `c_<county>` / `b_<barony>` / `<province_id>` (check if ImperatorToCK3 converter province mappings or Imperator game files exist on disk; otherwise match via province names/geography and verify against `00_landed_titles.txt`).

### Step 2: Check Special Building Slot Collisions
- In CK3, **a barony/province can only have ONE special building slot** (`special_building_slot` / `special_building`).
- Before placing a wonder in province `X`, grep `FCL1_core-export/history/provinces/*.txt` AND vanilla CK3 `history/provinces/` for `X` to see if that barony already has a `special_building_slot` (such as a Holy Site Grand Temple slot, a Mine, or a University!).
- **Collision rule:** If the county capital barony already has a special building (or is a Holy Site barony!), place the Imperator Great Wonder on an **adjacent non-conflicting castle/city barony inside the same county** (or let the user pick which barony gets it). Never overwrite a player's Holy Site Grand Temple slot!

### Step 3: Design Balanced CK3 Special Buildings & Tiers
- Define custom special buildings in `common/buildings/fcl1_imperator_wonders.txt`:
  - Translate Imperator `gw_effect_*` themes + tier (1–4) into balanced CK3 modifiers on par with vanilla mid-tier landmarks (not OP):
    - **Tier 1–2 ("Ancient Monument"):** small local prestige (`+0.2`), `+5%–10%` dev growth or tax, small thematic bonus (`+1` fort level / `+5%` levy / `+2` county opinion / `+3%` lifestyle XP).
    - **Tier 3–4 ("Great Wonder of Antiquity"):** upgradable or pre-built landmark comparable to vanilla landmarks (`+0.5` monthly prestige, `+15%` dev growth or `+1–2` tax, `+5%` lifestyle XP or thematic military/cultural bonus).
  - Reuse appropriate vanilla CK3 3D map models (`asset = { type = pdxmesh ... }`) and `type_icon` from vanilla `00_special_buildings.txt` so every wonder looks great on the map without custom 3D modeling.
  - Optional: allow **rebuilding/restoring** decayed ancient wonders for gold (e.g., Tier 1 → Tier 2 upgradeable building chain!) to give players a fun gold sink in CK3.

### Step 4: Dual Placement (New Games + Ongoing Mid-Campaign Save!)
- **For new games:** Add `890.1.1 = { special_building = fcl1_gw_<id> }` (or `special_building_slot = ...`) in province history (or solely via the `on_game_start_after_lobby` effect so you don't have to override dozens of `history/provinces/` files!).
- **For the ongoing mid-campaign CK3 save (CRITICAL):**
  - Hook a guarded scripted effect (`NOT = { has_global_variable = fcl1_imperator_wonders_placed }`) into **both** `on_game_start_after_lobby` AND `yearly_global_pulse`.
  - For each mapped province, verify `NOT = { has_special_building_slot = yes }` (verify exact CK3 1.19 trigger!), then call `add_special_building = fcl1_gw_<id>` (which automatically creates the slot and builds it on existing saves!).
  - Send a flavor notification event to human players whose realm contains newly recognized Imperator Great Wonders.

---

## 3. Verification Checklist
- Verify exact CK3 1.19 `add_special_building` / `add_special_building_slot` / `has_special_building` script syntax against vanilla `common/scripted_effects/` and `common/buildings/`.
- Verify zero collisions with Holy Site baronies (`FCL1_core-export/common/religion/holy_site_types/all_holy_sites.txt`) and vanilla special buildings.
- Check UTF-8 BOM (`EF BB BF`) on `.yml` and `.txt` files, `0` NBSP, balanced `{}` braces.
- Update `CHANGELOG.md` (and `descriptor.mod` / launcher `.mod` if creating `FCL1_imperator-legacy`).

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/06_imperator_great_wonders_import.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to extract the completed Great Wonders (both custom player-built wonders like Dacia's Tomb of Sveshtari and surviving historical Imperator wonders not already in vanilla CK3) from our final Imperator: Rome save (`campaign-2026-07-12-the-first/game-1-imperator-rome/save-games/FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome`) and add them to CK3 as balanced Special Buildings that work in our ongoing mid-campaign save.

Before writing any CK3 mod files:
1. Scan/parse the final `.rome` save to produce a complete table of all Great Works (name, Imperator province, owner, effects, tiers).
2. Map the non-vanilla / player-built wonders to exact CK3 counties & baronies, explicitly checking `FCL1_core-export/history/provinces/` and `all_holy_sites.txt` to avoid any special building or Holy Site slot collisions.
3. Present the curated list with proposed CK3 special building modifiers and ask whether to package them in a new `FCL1_imperator-legacy` submod (shared with Handover 05) or an existing mod.
4. After my approval, implement the buildings with save-compatible placement (`on_game_start_after_lobby` + `yearly_global_pulse` guard), verify CK3 1.19 syntax/UTF-8 BOM/braces, and update `CHANGELOG.md`.
```
