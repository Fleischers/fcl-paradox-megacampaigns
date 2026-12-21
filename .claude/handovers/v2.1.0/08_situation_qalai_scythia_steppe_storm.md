# Handover 08: New Situation — The Steppe Storm: Return of Qalai Scythia (1200–1300) (`v2.1.0`)

## Human Summary (Why We Want This Change)
In vanilla CK3, the mid-game crisis (c. 1200) is the generic Mongol Invasion, which has zero connection to our Imperator: Rome lore. Meanwhile, in our actual megacampaign export (`FCL1_core-export` v1.1.0), we already built something way cooler: **`Qalai Scythia` (`e_IR_Qalai`)**, a nomadic empire in Central Asia/Northern India ruled by the **`Vaisali-Kasake` (`house_vaisali_kasake`)** cadet house of Scythia's ancient Imperator dynasty (`dynn_irtock3_2596`)!

This handover creates a lore-integrated **Steppe Storm (1200–1300)** Situation where `Qalai Scythia` (or a revived `Vaisali-Kasake` Great Khan if `e_IR_Qalai` fell) rallies the eastern nomads to ride west and reclaim ancestral Scythia (Pontic Steppe / Caspian Steppe / Rus / Carpathia / Persia), creating an organic mid-game boss fight for both the Caliphate and Eastern Europe.

---

## 1. Exact Files & Campaign Context

| Purpose | File Path | Notes |
|---|---|---|
| Qalai Scythia & `house_vaisali_kasake` history | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/CHANGELOG.md` (`L16-L30`) | `e_IR_Qalai` + 6 nomadic kingdom vassals + `house_vaisali_kasake` (cadet of `dynn_irtock3_2596`, holds `blood_of_scythia_secondary`). |
| Bloodlines setup (Scythia exclusion) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/common/on_action/IRToCK3_game_start.txt` (`L87-L98`) | `house_vaisali_kasake` has `blood_of_scythia_secondary` ("Spirit of the Steppe"), NOT `blood_of_scythia`. |
| Existing Situation pattern | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/situation/situations/fcl1_rise_of_islam_situation.txt` | Reference for clean CK3 1.19 Situation structure. |
| Vanilla Mongol / Nomad invasion reference | `G:\SteamLibrary\steamapps\common\Crusader Kings III\game\events\story_cycles\story_cycle_mongol_invasion.txt` *(check local install)* | Reference for `nomad_government` / steppe khan army sizing and invasion CBs. |

---

## 2. Design Spec (Confirm Packaging & Tuning with User Before Implementing)

1. **Packaging:** Ask whether to place this inside a new `FCL1_steppe-storm` / `FCL1_late-game` submod or inside `FCL1_rise-of-islam`.
2. **Trigger & Fallback Revival (c. 1200–1220, Save Compatible):**
   - Checks on `yearly_global_pulse` starting `1200.1.1` (random yearly roll or fixed trigger by `1210.1.1`, guarded by global variable `fcl1_steppe_storm_started`).
   - **If `e_IR_Qalai` still exists and is AI-controlled:** Its ruler becomes the **Great Khan of Qalai Scythia** (gains `blood_of_scythia` to symbolize reclaiming the full ancestral mantle, martial/conqueror-style drive, war chest, and non-inheritable / 2-generation nomadic horse-archer host).
   - **If `e_IR_Qalai` was destroyed or is player-controlled:** Spawn a revived `house_vaisali_kasake` warlord on the eastern steppe frontier (`k_dzungaria` / `k_oghuz_il` / `k_caspian_steppe`) in an AI county, granting `e_IR_Qalai` and launching the westward migration.
   - *(Check with user: should vanilla Temujin / Mongol Invasion be disabled or left active alongside Qalai Scythia?)*
3. **Situation Phases (`fcl1_steppe_storm`, 1200–1300):**
   - **Phase 1 — Gathering of the Clans (5–10 years):** Warning event sent to all human players; eastern steppe realms get horse-archer/movement buffs; players bordering the steppe get a **"Fortify the Eastern Marches"** decision.
   - **Phase 2 — The Scythian Tide (c. 1210–1270):** Qalai Scythia aggressively pushes west toward `e_IR_Scythia` / `k_pontic_steppe` / `e_persia` / `k_dacia` using a custom kingdom-tier Steppe Conquest CB (respecting Rule 2.15: never completely unlands a human player!).
   - **Phase 3 — Fragmentation of the Horde (1270–1300 or after 2–3 Khan deaths):** Event armies fade, vassal opinion drops, and the horde fractures into successor khanates (mirroring the historical Golden Horde / Ilkhanate split)—leaving rich new rivals for late CK3 and EU4!
4. **Player Counterplay Decisions:**
   - **Submit as Tributary / Vassal** (temporary survival option for threatened border players).
   - **Form the Anti-Steppe Bulwark** (defensive alliance/troop boost when defending against Qalai Scythia).
   - **Assassinate / Challenge the Great Khan** (defeating the Khan in battle or slaying him accelerates Phase 3 Fragmentation).

---

## 3. Verification Checklist
- Verify `nomad_government` compatibility in CK3 1.19 (Khans of the Steppe DLC features already used in `FCL1_core-export`).
- Ensure Rule 2.15–2.18 compliance: custom Steppe CB must never unland a human player's last county.
- Check UTF-8 BOM (`EF BB BF`) on `.yml` and `.txt` files, `0` NBSP, balanced `{}` braces.
- Update `CHANGELOG.md` per `CLAUDE.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/08_situation_qalai_scythia_steppe_storm.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to build the **Steppe Storm: Return of Qalai Scythia (1200–1300)** mid-game Situation centered on `e_IR_Qalai` (`house_vaisali_kasake`), tying our Imperator: Rome Scythian history into CK3's mid-game crisis.

Before implementing:
1. Check `e_IR_Qalai`, `house_vaisali_kasake`, and `nomad_government` scripts in `FCL1_core-export` and vanilla CK3 1.19.
2. Ask me to confirm: (a) target mod vs new submod, (b) whether to suppress vanilla Mongols or keep both, and (c) desired army scale and target regions.
3. Implement cleanly with full mid-campaign save compatibility and human-player anti-unland safeguards, verify UTF-8 BOM & braces, and update `CHANGELOG.md`.
```
