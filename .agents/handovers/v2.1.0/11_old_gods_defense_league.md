# Handover 11: Defenders of the Ancient Faith — Counter-Crusade / Anti-Jihad Pact (`v2.1.0`)

## Human Summary (Why We Want This Change)
In Session 1 (`game-2-ck3/EVENTS.md`), Albion converted to Catholicism and immediately convinced the Pope to launch a **Catholic Crusade on Italic Tuscia**! In a megacampaign where most players carry unique Imperator: Rome faiths (`italic_pagan` / Tuscia, `hellenic_pagan` / Macedonia, `canaanite_pagan` / Numidia, `rabbinism` / Israel, `briton_paganism` / Albion, `dacian_pagan` / Dacia, `iberian_pagan` / Iberia, `scythian_pagan` / Scythia), vanilla CK3's Crusade and Jihad mechanics are heavily skewed in favor of massive Catholic/Ash'ari blobs—because ancient/reformed Imperator faiths don't have huge co-religionist swarms to join as defenders.

This handover gives non-Abrahamic (and Rabbinic) Imperator faiths a fair, dramatic defensive counter-mechanic when targeted by a **Great Holy War (Crusade / Jihad)**:
- **"Call the Defenders of the Ancient Faith" Decision:** When a ruler of an Imperator faith is the primary target of a Great Holy War, they can spend Piety/Prestige to raise a **war-bound defensive host** (scales moderately with the attackers' edge, disappears when the war ends) AND invite sympathetic neighboring non-Abrahamic/Imperator rulers (both players and AI) to join as defensive allies via an event!

---

## 1. Exact Files & Technical Context

| Purpose | File Path | Notes |
|---|---|---|
| Converted faiths list | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_core-export/common/religion/religion_types/IRtoCK3_all_religions.txt` | Verify exact faith/religion IDs for Italic (Tuscia), Hellenic (Macedonia), Canaanite (Numidia), Rabbinism (Israel), Brythonic Druidism, Zalmoxian, Iberic, Heptadic. |
| Existing war-bound defensive army pattern | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/events/fcl1_rise_of_islam_events.txt` (`L3-L42`) | Reference for `spawn_army = { war = scope:... inheritable = no }`. |
| Existing defender call-in pattern (`add_defender`) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/decisions/fcl1_rise_of_islam_decisions.txt` (`L90-L163`) | Reference for safely adding defenders (`set_called_to`, `add_defender`) without civil-war or ally conflicts. |
| Vanilla Great Holy War / Crusade CBs | `G:\SteamLibrary\steamapps\common\Crusader Kings III\game\common\casus_belli_types\00_religious_war.txt` *(check local install)* | Verify exact CB names (`undirected_great_holy_war`, `directed_great_holy_war`, `great_holy_war` triggers). |

---

## 2. Design Spec (Confirm Tuning with User Before Implementing)

1. **Eligibility Trigger (Who Counts as an "Ancient / Imperator Faith"?):**
   - Any landed ruler (human or AI; confirm whether AI can use a toned-down version too) who is **primary defender** in an active Great Holy War (`using_cb = undirected_great_holy_war` or `directed_great_holy_war`, verify exact CK3 1.19 CB keys!) whose faith is NOT Catholicism/Orthodoxy/Ash'ari (specifically: Imperator pagan faiths + Rabbinism + any player-reformed/created descendant of them).
   - Guarded by a per-war flag/cooldown (once per Great Holy War, cannot be spammed).
2. **Effect 1 — War-Bound "Defenders of the Ancient Faith" Army:**
   - Costs `250` Piety (or free if `piety < 250` so defenders aren't soft-locked).
   - Spawns a war-bound (`war = scope:ghw_war`, `inheritable = no`) defensive army sized reasonably to help hold the line without auto-winning (e.g., `25%–35%` of the attacker coalition's strength surplus, clamped to `[3,000, 15,000]` levies + thematic MaA such as heavy infantry/pikemen/bowmen).
   - Troops automatically disband as soon as the Great Holy War ends.
3. **Effect 2 — "Pact of the Old Gods" Defensive Call-In Event:**
   - Fires a flavor event to all independent/autonomous rulers within diplomatic range who share an Ancient/Imperator faith (or hold an Imperator Bloodline trait and are NOT of the attacking faith!)—offering three choices:
     - **Join the Defense!** (`add_defender` into the Great Holy War + `+250` Piety + `+30` mutual opinion with defender; respects Rule 2.1 ally limits or lets players decide RP-wise).
     - **Send Secret Subsidies** (`-200` gold → defender gains `+200` gold & `+15` opinion).
     - **Stay Neutral** (no penalty).
4. **Optional Bonus Flavor:**
   - If the defender **wins** the Great Holy War, grant a 20-year **"Bulwark of the Old Gods"** modifier (`+1.0` monthly piety, `+10` same-faith opinion, `+1` monthly prestige) and broadcast a short chronicle event.

---

## 3. Verification Checklist
- Verify exact CK3 1.19 Great Holy War CB identifiers and `on_great_holy_war_*` / `any_character_war` triggers against vanilla files.
- Ensure mid-campaign save compatibility (works even if a Crusade is *already* being prepared or active when the mod updates!).
- Check UTF-8 BOM (`EF BB BF`) on `.yml` and `.txt` files, `0` NBSP, balanced `{}` braces.
- Update `CHANGELOG.md` per `CLAUDE.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/11_old_gods_defense_league.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to add a **Defenders of the Ancient Faith** counter-Crusade / anti-Jihad mechanic (mid-campaign save compatible) so our Imperator: Rome faiths (Italic, Hellenic, Canaanite, Rabbinism, Druidic, Zalmoxian, Iberic, Heptadic) have a fun, fair defensive response when targeted by a Catholic Crusade or Islamic Great Holy War.

Before editing:
1. Verify the exact CK3 1.19 Great Holy War CB IDs and the exact Imperator faith IDs in `FCL1_core-export/common/religion/religion_types/IRtoCK3_all_religions.txt`.
2. Ask me to confirm: (a) target mod (`FCL1_rise-of-islam` vs new submod), (b) defensive army size bounds, and (c) whether AI defenders should also get a smaller version.
3. Implement cleanly, verify UTF-8 BOM & braces, and update `CHANGELOG.md`.
```
