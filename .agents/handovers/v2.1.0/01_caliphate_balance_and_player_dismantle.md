# Handover 01: Caliphate Snowball Balance & Player Dismantle Counterplay (`v2.1.0`)

## Human Summary (Why We Want This Change)
Right now, the Islamic Caliphate (`h_islamic_caliphate`) is almost impossible to fracture even after the Rise of Islam era ends:
- **Opinion stacking + marriage exploit:** `blood_of_muhammad` (`+30` direct vassal opinion), `blood_of_muhammad_secondary` (`+50` different culture, `+50` different faith), and the Rise of Islam Situation (`+40`/`+30` vassal opinion) stack up to **+120 opinion** with non-Ash'ari, non-Adnanite vassals—effectively disabling factions. Worse, because both traits are heritable (80%/60%), any human player who marries into the Abbasids permanently inherits `+30/+50/+50` opinion across all faiths and cultures.
- **Infinite `+1000%` development forever:** `blood_of_muhammad_development_modifier` (`development_growth_factor = 10.0`) keeps refreshing via quarterly/yearly pulses even after 1050, on *every* county the Caliph directly holds, turning their domain into 100-dev megacities.
- **100,000 permanent inheritable levies:** Both the starting 50k armies and the 900 wave 50k army are `inheritable = yes`, so the Caliph's doomstack never decays across generations.
- **Players can't dismantle the Hegemony:** `fcl1_dismantle_islamic_hegemony_cb` is locked behind `fcl1_ai_dismantle_islamic_hegemony_decision` (`is_ai = yes`) and stops working entirely once the Situation ends in 1050.

This handover tones down permanent Caliphate buffs so the Hegemony has a dramatic rise (890–1000) *and* a realistic path to decline/counterplay (1000+), while letting human players actually use the Dismantle CB.

---

## 1. Exact Files & Line References

| Purpose | File Path | Key Lines |
|---|---|---|
| Muhammad bloodline traits | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/common/traits/00_bloodlines.txt` | `L332-L358` (`blood_of_muhammad_secondary`, `blood_of_muhammad`) |
| Muhammad dev county modifier | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_bloodlines/common/modifiers/blood_of_muhammad_modifiers.txt` | `L1-L4` (`development_growth_factor = 10.0`) |
| Rise of Islam Situation phases | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/situation/situations/fcl1_rise_of_islam_situation.txt` | `L89-L182` (`vassal_opinion`, `fcl1_dismantle_hegemony_cb_unlocked`) |
| Setup armies, 900 50k army, dev pulse | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/scripted_effects/fcl1_rise_of_islam_effects.txt` | `L106-L144`, `L266-L285`, `L985-L1008` |
| Dismantle CB | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/casus_belli_types/fcl1_rise_of_islam_wars.txt` | `L180-L232` (`fcl1_dismantle_islamic_hegemony_cb`) |
| AI-only Dismantle decision | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/decisions/fcl1_rise_of_islam_decisions.txt` | `L871-L933` (`fcl1_ai_dismantle_islamic_hegemony_decision`) |
| On-actions (`quarterly_playable_pulse`, `yearly_global_pulse`) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/common/on_action/fcl1_rise_of_islam_on_actions.txt` | `L94-L132` |
| Localization (UTF-8 BOM required) | `campaign-2026-07-12-the-first/game-2-ck3/mod/FCL1_rise-of-islam/localization/english/fcl1_rise_of_islam_l_english.yml` | Dismantle CB / decision keys |
| Changelogs (mandatory per `CLAUDE.md`) | `FCL1_bloodlines/CHANGELOG.md` and `FCL1_rise-of-islam/CHANGELOG.md` | Under open version / `## [Unreleased]` |

---

## 2. Proposed Changes (Confirm Final Numbers with User Before Editing)

1. **Rebalance `blood_of_muhammad` & `blood_of_muhammad_secondary` (`FCL1_bloodlines`):**
   - Lower `blood_of_muhammad` `direct_vassal_opinion` from `30` → `10` (or `15`).
   - Lower `blood_of_muhammad_secondary` `different_culture_opinion` and `different_faith_opinion` from `50` / `50` → `10` / `10` (closing the player marriage exploit).
   - If the Caliph still needs early stability during 890–950, keep the strong temporary `vassal_opinion` inside `situation_fcl1_rise_of_islam_buildup` / `situation_fcl1_rise_of_islam_900_burst` (which naturally drops to `+5` in 950 and `0` in 1000).
2. **Scope & Cap `blood_of_muhammad_development_modifier`:**
   - Reduce `development_growth_factor` from `10.0` (+1000%) → `1.5` or `2.0` (+150%–200%), **and** in `fcl1_ensure_muhammad_development_bloodline_effect`:
     - Only apply while `current_date < 1050.1.1` (Rise of Islam golden age), **and/or**
     - Restrict to the Caliph's `capital_county` (or `title:c_mecca`) instead of `every_held_title`.
3. **Curb Inheritable Caliphate Levies:**
   - In `fcl1_process_ashari_900_burst_effect` (`L999-L1007`), change the 900 wave 50,000-levy army from `inheritable = yes` to `inheritable = no` (or reduce to 25,000–35,000 non-inheritable).
   - Optionally check if the starting 50,000 armies (`L111-L144`) should keep only one 20k stack inheritable while the other 30k are non-inheritable (note: affects new games; for existing saves, also consider an optional post-1000 consolidation-phase decay/cleanup or leave existing armies alone and rely on the Dismantle CB + opinion nerfs).
4. **Unlock `fcl1_dismantle_islamic_hegemony_cb` for Human Players:**
   - Update `fcl1_dismantle_islamic_hegemony_cb` `allowed_for_character` and `valid_to_start` so independent human players (kingdom/empire tier, non-Ash'ari, bordering or at sufficient strength/realm size, e.g., `current_date >= 1000.1.1`) can declare it directly from the standard Declare War UI **without** needing the hidden AI-only flag—and keep it available even after `1050.1.1` when the Situation ends.
   - Alternatively (or additionally), add a clear player-facing **Dismantle the Islamic Hegemony** decision with Prestige/Piety cost and a clean truce/cooldown check, while keeping `fcl1_ai_dismantle_islamic_hegemony_decision` functional for large AI realms.
   - Add proper `on_white_peace` and `on_defeat` truce/prestige effects to `fcl1_dismantle_islamic_hegemony_cb` (currently missing!).

---

## 3. Implementation Rules & Verification
- Read `.claude/skills/ck3-scripting-and-cb-pitfalls.md` and `.claude/skills/ck3-localization-encoding.md` before editing.
- Ensure **mid-campaign save compatibility**: changes to traits, modifiers, pulses, and CB triggers must apply cleanly to an existing save without corrupting active wars or situations.
- Verify UTF-8 BOM (`EF BB BF`) on every `.yml` and modified `.txt` file, `0` NBSP characters, and balanced `{}` braces.
- Update both `FCL1_bloodlines/CHANGELOG.md` and `FCL1_rise-of-islam/CHANGELOG.md` per `CLAUDE.md`.

---

## Ready-to-Paste Prompt for Separate Agent

```markdown
Read `.claude/handovers/v2.1.0/01_caliphate_balance_and_player_dismantle.md`, `CLAUDE.md`, `.claude/skills/ck3-scripting-and-cb-pitfalls.md`, and `.claude/skills/ck3-localization-encoding.md` first.

I want to rebalance the Islamic Caliphate snowball and unlock `fcl1_dismantle_islamic_hegemony_cb` for human players across `FCL1_bloodlines` and `FCL1_rise-of-islam` (must be safe to load into our ongoing mid-campaign CK3 save).

Before editing, present your exact proposed numbers for:
1. `blood_of_muhammad` and `blood_of_muhammad_secondary` opinion bonuses.
2. `blood_of_muhammad_development_modifier` rate, scope (capital/Mecca vs. all held counties), and date cutoff.
3. Caliphate 900-wave levy inheritability/size.
4. Player eligibility requirements for `fcl1_dismantle_islamic_hegemony_cb` (including post-1050 availability and missing `on_defeat`/`on_white_peace` blocks).

Wait for my confirmation on the numbers, then implement the changes, verify syntax/braces/UTF-8 BOM, and update `CHANGELOG.md` in each touched mod.
```
