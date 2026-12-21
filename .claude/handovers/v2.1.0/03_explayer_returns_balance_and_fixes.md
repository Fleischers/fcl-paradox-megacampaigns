# Handover 03: Ex-Player Return Invasions — Balance, Caliphate Immunity & Interactivity (`v2.1.0`)

## Human Summary (Why We Want This Change)
The new v2.0.0 **Ex-Player Dynasty Return Invasions** are awesome for keeping Imperator history alive, but an audit found four real gameplay issues and a great flavor opportunity:
1. **Caliphate auto-vassalization bug (900–1000):** Returning claimants (except Kavaland) adopt the target capital's faith. If a dynasty returns into an Ash'ari county during 900–1000, the monthly `fcl1_force_independent_ashari_ai_vassalization_effect` will immediately **force-vassalize the brand-new independent kingdom straight into the Caliphate**!
2. **Unbeatable MaA doomstacks against players in fallback Passes 4–5:** The CB spawns `2.0x` defender+ally levies (up to 120k) *plus* **67 fixed stacks of elite Men-at-Arms** (including 12 stacks of trebuchets!), all supply-free. Because Passes 4–5 allow targeting an AI vassal beneath a *human player* top liege, a player can get hit by a massive supply-free doomstack out of nowhere.
3. **No yearly throttle:** If 2–4 ex-player dynasties hit 2 unlanded years together, multiple huge invasions can fire on the same January 1 pulse.
4. **Pure popup + fragile post-victory survival:** `fcl1_explayer_return.0001` only has an "OK" button, and victorious returning rulers have no cultural/control stabilization modifier, making them prone to instant populist revolts.

---

## 1. Exact Files & Line References

| Purpose | File Path | Key Lines |
|---|---|---|
| Return invasion CB (armies + garrison) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/casus_belli_types/fcl1_explayer_returns_wars.txt` | `L58-L83` (67 MaA stacks), `L274-L287` (garrison) |
| Levy scaling script values | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/script_values/fcl1_explayer_returns_values.txt` | `L1-L61` |
| Target duchy triggers (Passes 4–5) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_triggers/fcl1_explayer_returns_triggers.txt` | `L38-L87` |
| Claimant faith, launch & dispatcher | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_effects/fcl1_explayer_returns_effects.txt` | `L660-L667` (faith), `L929-L931` (event), `L1226-L1337` (dispatcher) |
| Forced Ash'ari AI vassalization | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_effects/fcl1_rise_of_islam_effects.txt` | `L1048-L1133` |
| Return notification event | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/events/fcl1_explayer_returns_events.txt` | `L1-L21` |
| Return localization (UTF-8 BOM) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/localization/english/fcl1_explayer_returns_l_english.yml` | Event & modifier keys |

---

## 2. Implementation Spec

1. **Prevent Immediate Caliphate Absorption:**
   - In `fcl1_force_independent_ashari_ai_vassalization_effect` (`fcl1_rise_of_islam_effects.txt:L1066-L1074`), exclude rulers who have a new character/title flag (e.g., `has_character_flag = fcl1_return_independence_shield`, set for 25–30 years on return victory) OR who hold any `k_fcl1_return_*` title.
   - Also check with the user whether non-Kavaland returning dynasties should still adopt the target capital's faith or prefer a non-Ash'ari / ancestral faith when possible.
2. **Scale Men-at-Arms & Protect Human Defenders:**
   - Replace the hardcoded 67 MaA stacks in `fcl1_explayer_returns_wars.txt:L58-L83` with tiered scaling based on defender strength (e.g., Small `<5k`, Medium `5k–20k`, Large `>20k`), **and** apply a softer multiplier (e.g., `1.2x–1.35x` instead of `2.0x` + fewer MaA stacks) whenever `scope:defender = { is_ai = no }` so a human player defending an AI vassal in Passes 4–5 gets a fair, winnable boss fight rather than an unwinnable wipe.
   - Add a per-year global throttle in `fcl1_process_explayer_returns_effect` (e.g., max **1** return invasion launched per yearly pulse; other eligible dynasties stay at threshold and fire on subsequent years).
3. **Interactive Player Choices in `fcl1_explayer_return.0001`:**
   - Keep the defender's option as a war response.
   - For non-defender human players, add flavorful options:
     - **A. "Acknowledge the news"** (default, no cost).
     - **B. "Secretly fund their restoration"** (costs `250` gold; grants the claimant `+350` gold, `+50` mutual opinion, and optionally a weak hook/favor; only shown if player has `gold >= 250` and is not allied with defender).
     - **C. "Denounce the upstart pretender"** (grants `+75` prestige, `-25` opinion with claimant, `+15` opinion with defender).
4. **Post-Victory Stabilization Modifier ("Ancestral Restoration"):**
   - Create a 25-year character modifier (`fcl1_ancestral_restoration_modifier`) in `common/modifiers/` granted on `fcl1_explayer_return_duchy_cb` victory: modest `+monthly_county_control_growth_factor`, `+county_opinion_add = 15`, and faster culture/faith conversion so the returned kingdom doesn't immediately implode to populist rebels.

---

## 3. Verification Checklist
- Mid-campaign save compatible (no broken scopes if an existing return war is already in progress when updating!).
- Check UTF-8 BOM (`EF BB BF`) on `.yml` and all modified `.txt` files, `0` NBSP, balanced `{}` braces.
- Update `FCL1_rise-of-islam/CHANGELOG.md` per `CLAUDE.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/03_explayer_returns_balance_and_fixes.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to polish and rebalance the Ex-Player Dynasty Return Invasions in `FCL1_rise-of-islam`:
1. Prevent newly returned ex-player realms from being auto-vassalized by `fcl1_force_independent_ashari_ai_vassalization_effect` during 900–1000.
2. Replace the hardcoded 67 MaA stacks with strength-tiered scaling (and fairer scaling if `scope:defender` is a human player in Passes 4–5), plus cap launches to 1 return invasion per yearly pulse.
3. Add interactive choices to `fcl1_explayer_return.0001` (Acknowledge / Secretly Fund / Denounce) and a 25-year "Ancestral Restoration" stabilization modifier on victory.

Ask me to confirm any preference on returning dynasties' faith (target capital vs. ancestral) and the exact MaA tiers before editing. Then implement cleanly (save-compatible), verify UTF-8 BOM & braces, and update `FCL1_rise-of-islam/CHANGELOG.md`.
```
