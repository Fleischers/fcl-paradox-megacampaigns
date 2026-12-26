# FCL1 Steppe Storm

Standalone companion submod for `FCL1_core-export` and `FCL1_bloodlines` adding the **Steppe Storm: Return of Qalai Scythia (1200–1300)** mid-game Situation.

## Installation (After Merging)

Copy the repo-local launcher descriptor `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_steppe-storm.mod` into:

```text
%USERPROFILE%\Documents\Paradox Interactive\Crusader Kings III\mod\
```

Then add **FCL1 Steppe Storm** to your launcher playset after **FCL1 core export** and **FCL1 Bloodlines**.

## Vanilla Mongols

This submod does **not** override or disable the vanilla Mongol Invasion (`story_cycle_mongol_invasion`). If you want Qalai Scythia to be the sole 13th-century steppe crisis, disable the Mongol Invasion via CK3's **Mongol Invasion** game rule at campaign start.

## Design Overview

- **Trigger (Mid-Campaign Save Compatible):** Checked on `yearly_global_pulse` from `1200.1.1` (15% chance per year, guaranteed by `1210.1.1`), guarded by `global_var:fcl1_steppe_storm_started`.
- **Great Khan Elevation or Revival:**
  - If `e_IR_Qalai` exists and is AI-controlled, its ruler becomes the **Great Khan of Qalai Scythia** (`blood_of_scythia`, `fcl1_great_khan_of_qalai`, war chest, and a non-inheritable ~30k horse-archer host).
  - If `e_IR_Qalai` is destroyed, a revived `house_vaisali_kasake` warlord (`sarmatian`, `scythian_pagan`) spawns on an AI frontier county in `k_dzungaria`, `k_oghuz_il`, or `k_caspian_steppe` and receives `e_IR_Qalai`.
  - If `e_IR_Qalai` is held by a human player, the player's empire is left completely untouched (Rule 2.16/2.17) and the revived `house_vaisali_kasake` warlord instead raises the titular banner `e_fcl1_qalai_horde`.
- **Phases (1200–1300):**
  1. **Gathering of the Clans** (~6 years): Warning event to all human players, nomad mobilization buffs, and **Fortify the Eastern Marches**.
  2. **The Scythian Tide** (until `1270.1.1` or 3 Khan deaths): Aggressive westward conquest using `fcl1_qalai_steppe_conquest_cb` (`group = invasion`).
  3. **Fragmentation of the Horde** (`1270.1.1`–`1300.1.1` or after 3 Khan deaths / accelerated by player assassination or battlefield defeats): Non-capital successor kingdoms/duchies break away into rival khanates with 5-year truces, and the Situation ends at `1300.1.1`.
- **Player Anti-Unland Protection (Rules 2.15–2.16):** `fcl1_qalai_steppe_conquest_cb` never strips a human player's capital/last county; affected human defenders are vassalized instead of unlanded.
- **Player Counterplay Decisions:**
  - **Fortify the Eastern Marches** (Gathering / Tide): Strengthen frontier defense (`+3` defender advantage, `+1` fort level and `+25%` garrison size on up to 3 border counties for 10 years).
  - **Submit to the Great Khan** (Gathering / Tide): End active wars with the Khan, swear fealty as a protected vassal (minimum feudal obligations if feudal), and pull the Khan into existing external defensive wars.
  - **Form the Anti-Steppe Bulwark** (Tide): Gain defensive bonuses for 5 years, plus a temporary war-bound defensive host if currently defending against Qalai Scythia.

## In-Game Checks

1. Load a save near `1200.1.1` (or advance to `1210.1.1`) and verify `fcl1_steppe_storm` appears in the Situations window and `fcl1_steppe_storm.0001` fires for human players.
2. Confirm the Great Khan receives `blood_of_scythia`, `fcl1_great_khan_of_qalai`, gold/prestige, and ~30k non-inheritable horse-archer troops.
3. Verify the phase transitions (`Gathering` -> `Tide` -> `Fragmentation` -> end at `1300.1.1`), and confirm slaying the Khan or defeating him twice accelerates Fragmentation.
4. Test `fcl1_qalai_steppe_conquest_cb` against an AI kingdom and against a human player to confirm human capital/last county protection (Rule 2.15–2.16).
5. Test all three player counterplay decisions (`Fortify the Eastern Marches`, `Submit to the Great Khan`, `Form the Anti-Steppe Bulwark`) and verify clean localization with no raw keys.
