---
name: ck3-scripting-and-cb-pitfalls
description: Avoid silent CK3 1.19 scripting bugs in Casus Belli definitions, Conqueror AI war logic, vassalization/war interactions, pulses/on_actions, converter government overrides, migration decisions, and 1.19 modifiers.
---

# CK3 1.19 scripting & Casus Belli pitfalls

Use this skill whenever writing or debugging CK3 `common/casus_belli_types/`, `common/on_action/`, `common/decisions/`, `common/scripted_effects/`, `common/situations/`, or `common/traits/` across `FCL1_core-export`, `FCL1_bloodlines`, and `FCL1_rise-of-islam`.

## 1. Casus Belli & Conqueror AI traps

- **`group = event` disables UI and AI declarations:**
  In vanilla `00_casus_belli_groups.txt`, `event` sets `can_only_start_via_script = yes`. Even with `ai_score = { value = 100000 }`, neither AI nor players can ever declare a `group = event` CB unless script explicitly calls `start_war`. Use `group = vassalization`, `subjugation`, `invasion`, `conquest`, or `independence` when a CB should be declarable by AI or through the Declare War UI.
- **`trait = conqueror` disables normal AI war declarations (`ai_war_chance = -100`):**
  1. Giving a character `trait = conqueror` in history **without** creating `story_conqueror` makes them completely pacifist (`ai_war_chance = -100` with no Conqueror war script running). Always start `create_story = story_conqueror` in `on_game_start_after_lobby` (after game rules finalize, matching vanilla `game_start.txt`).
  2. Vanilla's `ai_conqueror_yearly_effect` (`00_ai_conqueror_effects.txt`) only passes a hardcoded list of vanilla CBs into `ai_start_best_war`. Any custom CB intended for a Conqueror AI must also be evaluated explicitly (e.g. in `yearly_global_pulse` when `is_ai = yes`, `is_at_war = no`, `has_trait = conqueror`, and `NOT = { has_character_flag = conqueror_pacing_flag }`) via:
     ```pdx
     ai_start_best_war = {
         cb = { <custom_cb_key> }
         is_valid = {}
     }
     ```
     `ai_start_best_war` natively respects truces, alliances, hostages, military strength, and `valid_to_start`.
- **Realm-targeting (`target_titles = none`) CB checklist:**
  - Include `ai_only_against_neighbors = yes` when neighbor-restricted so AI evaluation does not scan the entire map.
  - Add `ai_score = { ... }` (since `target_titles = none` has no titles to generate hardcoded title war score).
  - Add realm warscore settings (`ticking_war_score_targets_entire_realm = yes`, `attacker_wargoal_percentage = 0.8`, `attacker_score_from_occupation_scale = 150`, `attacker_score_from_battles_scale = 150`, `defender_score_from_battles_scale = 150`, `max_attacker_score_from_occupation = 150`, `max_defender_score_from_occupation = 150`).
  - Set `on_primary_attacker_death = inherit`, `on_primary_defender_death = inherit`, `attacker_allies_inherit = yes`, `defender_allies_inherit = yes`.
  - Always apply truces in **all three** outcomes: `add_truce_attacker_victory_effect = yes` (`on_victory`), `add_truce_white_peace_effect = yes` (`on_white_peace`), and `add_truce_attacker_defeat_effect = yes` (`on_defeat`).
  - Guard against invalid vassalization targets (`highest_held_title_tier < tier_hegemony`, `NOT = { government_has_flag = cannot_be_vassal_or_liege }`).

## 2. Vassalization & active war interactions

- **Subjugating a ruler while usurping their top-tier title MUST use a single `title_and_vassal_change`:**
  Never resolve `change_title_holder` on a King/Emperor's highest title(s) in one `resolve_title_and_vassal_change` and then `change_liege` on `scope:defender` in a second transaction! Dropping `scope:defender`'s tier first immediately releases all of their direct vassals whose tier is `>=` `scope:defender`'s remaining tier as **independent**. Always queue `change_title_holder` (top title(s)), `every_vassal = { limit = { primary_title.tier >= tier_county } change_liege = { liege = scope:attacker ... } }`, and `scope:defender = { change_liege = { liege = scope:attacker ... } }` inside the **same** `title_and_vassal_change` before calling `resolve_title_and_vassal_change`.
- **`change_liege` does NOT clean up or join existing wars automatically:**
  - If the submitting ruler is currently at war *with* their new liege, explicitly end those wars first (`end_war = invalidated`) before resolving `change_liege`.
  - Pre-existing defensive wars declared *before* vassalization continue against the vassal alone unless script explicitly adds the new liege via `add_defender = <liege_scope>` (filter out civil/liege wars so the liege is never added against their own vassal or themselves).
- **External wars against Hegemony/Empire vassals:**
  In CK3, external rulers can sometimes declare war directly on a vassal (or a war can drag on without the top liege). When adding helper decisions to summon a Hegemon/liege into a defensive war, use `war_days >= <days>`, verify `primary_defender = root`, verify `primary_attacker.top_liege != root.top_liege`, and ensure the liege is neither already a `is_participant` nor `is_allied_to = primary_attacker`.

## 3. On-actions, pulses & cross-mod startup order

- **`monthly_global_pulse` does NOT exist in CK3:**
  Referencing `monthly_global_pulse` in `common/on_action/` fails silently and never runs. Use:
  - `yearly_global_pulse` for global annual maintenance,
  - `quarterly_playable_pulse` / `three_year_playable_pulse` / `five_year_playable_pulse` (character-scoped) for sub-yearly ruler checks, or
  - a Situation's `on_monthly` block for monthly situation-wide maintenance.
- **`on_game_start` vs `on_game_start_after_lobby`:**
  `FCL1_bloodlines` assigns dynasty bloodline traits in `on_game_start_after_lobby`, and CK3 game rules finalize after lobby. Any startup logic in `FCL1_rise-of-islam` or companion mods that checks bloodline traits (`has_trait = blood_of_muhammad_secondary`) or game rules (`no_conquerors_frequency`) MUST run in `on_game_start_after_lobby`, not `on_game_start`.

## 4. Converter government overrides & realm migration decisions

- **`irtock3_setup_governments` overrides title/character history governments at start:**
  Changing a title or ruler to `nomad_government` (or another special government) in `history/` alone will be overwritten at game start by `irtock3_setup_governments` in `FCL1_core-export/common/scripted_effects/irtock3_scripted_effects.txt`. Always exempt those titles/holders inside `irtock3_setup_governments` as well.
- **Migration / escape decision checklist (`Flee to Germania`, `Ashkenazi Escape`, etc.):**
  - `set_realm_capital` requires a **`tier_county`** title (`c_*`), never a duchy or kingdom.
  - When migrating a `clan_government` or `tribal_government` ruler into feudal Europe, convert `tribal_holding` provinces to `castle_holding` (`set_holding_type = castle_holding`) and switch government (`change_government = feudal_government`) when appropriate.
  - Skip `vassal_contract_set_obligation_level` if the ruler ends up independent (`is_independent_ruler = no` check required, otherwise CK3 logs errors).
  - Filter out minor baronies (`tier >= tier_county`) or surrender each county/barony to its local county/duchy holder so stray baronies aren't left behind or dumped on a distant ruler.

## 5. CK3 1.19 trait, modifier & UI localization syntax

- **Traits (`common/traits/`):** Do not use legacy `opposites` or obsolete pre-1.13 scheme modifiers (`hostile_scheme_power_*`, `hostile_scheme_resistance_*`). Use CK3 1.19 keys such as `scheme_success_chance` (or `owned_hostile_scheme_success_chance_add`), `enemy_hostile_scheme_success_chance_add`, `enemy_hostile_scheme_phase_duration_add`, and `<maa_type>_maintenance_mult` (e.g. `light_cavalry_maintenance_mult`).
- **Holy sites (`all_holy_sites.txt`):** Every new or moved holy site `<id>` requires `barony = b_<barony>` to be a de jure barony of `county = c_<county>` in `00_landed_titles.txt`, plus both `holy_site_<id>_name` and `holy_site_<id>_effect_name` in a UTF-8-with-BOM `.yml` file. Never mutate a shared holy site ID in place if multiple faiths reference it.
- **Game concepts in localization:** Always lowercase concept keys with `|E` (e.g. `[ruler|E]`, `[holy_site|E]`), never raw unformatted concept tokens.
