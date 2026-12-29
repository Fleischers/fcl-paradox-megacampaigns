# Handover 05: Import Imperator: Rome Treasures & Campaign Relics as CK3 Artifacts (`v2.1.0`)

## Human Summary (Why We Want This Change)
During Imperator: Rome, players collected ancient **Treasures** (reliquaries, statues, weapons, scrolls) and created unforgettable campaign stories (see `game-1-imperator-rome/EVENTS.md`), yet `ImperatorToCK3` did **not** carry over any Imperator treasures into `FCL1_core-export` (only vanilla CK3 historical artifacts exist).

Bringing over a curated, balanced set of **real Imperator: Rome Treasures** from the final save—plus a few iconic **FCL1 Campaign Relics** (e.g., Tuscia's *Crown of the Italic Victor*, Numidia/Iberia's *Spoils of Carthage*, the *Albion–Israel Covenant of Eternal Friendship*, Dacia's *Sveshtari Reliquary*, Macedonia's *Argead Diadem*)—gives every surviving and returning megacampaign realm tangible Royal Court / inventory heirlooms connecting Game 1 to Game 2.

---

## 1. Verified Source Data & Exact Files

| Purpose | File Path | Verified Status |
|---|---|---|
| Final Imperator: Rome save | `campaign-2026-07-12-the-first/game-1-imperator-rome/save-games/FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome` | ZIP archive (`gamestate`, ~249 MB binary `SAV01...` format). Confirmed **`642` `treasure_` entries** inside (e.g. `treasure_tomb_of_semele`, `treasure_sphinx_of_the_naxians`, `cr_treasure_skins_of_the_gorilla_02`). |
| Imperator parser reference | `src/imperator-rome-parser/index.ts` | Lists the 10 Imperator player tags (`ETR`, `TAR`, `GET`, `MAC`, `SCY`, `REM`, `ARM`, `ICE`, `SUI`, `MAU`) and notes melted-save handling. |
| Imperator campaign lore | `campaign-2026-07-12-the-first/game-1-imperator-rome/EVENTS.md` | Full session chronicle for custom FCL1 campaign relics. |
| CK3 campaign current state | `campaign-2026-07-12-the-first/game-2-ck3/EVENTS.md` | Active CK3 players: **Numidia**, **Albion**, **Israel**, **Macedonia**, **Tuscia**. |
| Existing CK3 artifact scripts (vanilla only) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/common/scripted_effects/00_ep1_artifact_creation_effects.txt` | Reference for CK3 1.19 `create_artifact` syntax, `type`, `visuals`, `rarity`, `modifier`, and `history`. |
| Imperator dynasty IDs in CK3 | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_effects/fcl1_explayer_returns_effects.txt` | `L1226-L1337` maps all 11 Imperator dynasties (`dynn_irtock3_*`) to cultures & bloodlines. |

---

## 2. Recommended Architecture & Extraction Workflow

### Step 1: Extract Real Treasures from the Final Imperator Save
- Inspect `FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome`:
  - Check if a save melter (e.g., `rakaly`) or pre-melted file is available locally; if not, write a small Python script (saved under scratch or `src/imperator-rome-parser/`) to scan the binary `gamestate` `treasure_database` / country treasuries & holy site slots and dump all treasures owned by player tags (`ETR`, `TAR`, `GET`, `MAC`, `SCY`, `REM`, `ARM`, `ICE`, `SUI`, `MAU`, plus Israel/Judea if present).
  - Cross-reference treasure keys with Imperator: Rome's localization files (if installed locally) or infer clean human names/lore.
- **Curate rather than dump all 642:** Converting hundreds of minor treasures would spam Royal Courts and hurt performance/balance. Present a curated shortlist to the user:
  - **2–3 signature real Imperator treasures per former player realm** (prioritizing treasures held in their capital/holy sites at end of Imperator, ~20–30 artifacts total).
  - **Optional 5–8 bespoke FCL1 Campaign Relics** based on `game-1-imperator-rome/EVENTS.md` (e.g., *Crown of the Italic Victor* for Tuscia, *Scroll of Eternal Friendship* for Albion/Israel, *Spoils of Carthage* for Numidia/Iberia, *Argead Banner* for Macedonia, *Sveshtari Burial Gold* for Dacia).

### Step 2: Decide Packaging (Confirm with User)
- **Option A (Recommended):** New lightweight companion submod `FCL1_imperator-legacy` (depends on `FCL1_core-export`, shared with Handover 06 Great Wonders) so core export stays clean and easy to toggle.
- **Option B:** Put directly inside `FCL1_core-export` or `FCL1_rise-of-islam`.

### Step 3: Implement CK3 Artifacts (Balanced & Save-Compatible)
- Define custom artifact modifiers in `common/modifiers/fcl1_imperator_artifacts_modifiers.txt` (keep bonuses modest and flavorful — comparable to vanilla `masterwork`/`famed`/`illustrious` artifacts: e.g., `+0.2–0.5` prestige/piety, `+5%` lifestyle XP, `+2–4` opinion, `+2–3` prowess or advantage, NOT stat inflation).
- Create scripted spawning effects (`common/scripted_effects/fcl1_imperator_artifacts_effects.txt`) using valid CK3 1.19 `create_artifact = { name = ... description = ... template = ... type = ... visuals = ... rarity = ... modifier = ... save_scope_as = ... }` and `set_artifact_history` referencing antiquity / Imperator origin.
- **Mid-Campaign Save Compatibility (CRITICAL):**
  - Hook the spawner into **both** `on_game_start_after_lobby` AND `yearly_global_pulse`, guarded by a persistent global variable (`NOT = { has_global_variable = fcl1_imperator_artifacts_spawned }`).
  - Resolve recipients dynamically: prefer the living human player / landed dynasty head of each Imperator dynasty (`dynn_irtock3_*`), falling back to the current holder of the ancestral kingdom/capital county so every artifact lands in a real ruler's court even in an ongoing save.
  - Send a short flavor event or toast to human players informing them which ancient relics were recovered/cataloged in their treasury.

---

## 3. Verification Checklist
- Confirm every `type`, `visuals`, `template`, and modifier key matches vanilla CK3 1.19 (`common/artifacts/types/`, `common/artifacts/visuals/`, `common/artifacts/templates/`).
- Confirm artifacts survive save/reload, display proper names/descriptions (UTF-8 BOM `.yml`), and do not spawn twice when reloading.
- Verify UTF-8 BOM (`EF BB BF`) on `.yml` and `.txt` files, `0` NBSP, balanced `{}` braces.
- Update `CHANGELOG.md` (and create `descriptor.mod` + launcher `.mod` + `CHANGELOG.md` if creating a new submod per `CLAUDE.md`).

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/05_imperator_artifacts_import.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to bring iconic Treasures from our Imperator: Rome campaign (`campaign-2026-07-12-the-first/game-1-imperator-rome/save-games/FCL1-2026-11-21-OBSERVER-1229-EDITED-1.rome`) — plus a few custom relics from `game-1-imperator-rome/EVENTS.md` — into CK3 as Royal Court / inventory artifacts that work in our ongoing mid-campaign save.

Before writing any CK3 mod files:
1. Extract the treasures held by the Imperator player nations (`ETR`, `TAR`, `GET`, `MAC`, `SCY`, `REM`, `ARM`, `ICE`, `SUI`, `MAU`, and Israel if present) from the final `.rome` save.
2. Present a curated shortlist (2–3 real Imperator treasures per nation + suggested custom FCL1 campaign relics) with proposed CK3 artifact slots, rarities, and balanced modifiers, and ask whether to package this in a new `FCL1_imperator-legacy` submod (shared with Great Wonders) or an existing mod.
3. Once I approve the list, implement the artifacts with save-compatible spawning (`on_game_start_after_lobby` + `yearly_global_pulse` with global flag guard), verify CK3 1.19 syntax/UTF-8 BOM/braces, and update `CHANGELOG.md`.
```
