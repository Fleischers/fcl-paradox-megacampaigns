# FCL1_rise-of-islam changes

## [Unreleased]

### Added
- Add a one-time `30,000`-levy non-inheritable Year 1000 event army (`fcl1_caliphate_1000_phase_army` via `fcl1_process_ashari_1000_phase_troops_effect`) for the living `h_islamic_caliphate` holder during the Year 1000 phase (`1000.1.1` <= `current_date` < `1050.1.1`).
- Add pre-1000 **Abbasid Caliphate Resurrection** (`fcl1_process_abbasid_resurrection_effect`, `fcl1_abbasid_resurrection_cb`, and player alert event `fcl1_islam.0030`): if `h_islamic_caliphate` ceases to exist before `1000.1.1`, an Abbasid bloodline claimant (or newly spawned 24-year-old `house_fcl1_abbasid` scion) rallies a temporary landless host and attacks the holder of Mecca (`title:d_mecca`) with scaled supply-free armies (minimum `30,000` levies + Men-at-Arms with era-appropriate `mangonel` siege engines), restoring `h_islamic_caliphate` as an Ash'ari Clan hegemony centered in Mecca on victory (5-year cooldown on defeat/white peace/invalidation; 1-year retry cooldown if war declaration fails).
- Add 30-year `fcl1_return_independence_shield` character flag and permanent `k_fcl1_return_*` exclusions inside `fcl1_force_independent_ashari_ai_vassalization_effect` so newly returned ex-player kingdoms are not immediately auto-vassalized into the Caliphate during `900`–`1000`.
- Add 25-year `fcl1_ancestral_restoration_modifier` (`+50%` monthly county control growth, `+15` popular opinion, `+10` different culture opinion, `+10` different faith opinion) granted on `fcl1_explayer_return_duchy_cb` victory to stabilize newly restored realms.
- Add interactive options to `fcl1_explayer_return.0001` for non-defender players: keep Acknowledge (no cost), add Secretly fund their restoration (`-250` gold; claimant gains `+350` gold and `+50` mutual decaying opinion; hidden when `<250` gold, claimant is dead, or allied to defender, and guarded against claimant death before clicking), and Denounce the upstart pretender (`+75` prestige, `-25` claimant opinion, `+15` defender opinion).

### Changed
- Curb inheritable Caliphate event levies for new games / ungranted saves: keep only the first starting `20,000`-levy stack (`fcl1_caliphate_starting_army`) inheritable, change the other `30,000` starting levies (`fcl1_caliphate_bonus_army` + `fcl1_caliphate_reinforcement_army`) to `inheritable = no`, and reduce the 900-phase army (`fcl1_caliphate_900_phase_army`) from `50,000` inheritable levies to `35,000` non-inheritable levies (existing mid-campaign armies are untouched).
- Keep `fcl1_ensure_muhammad_development_bloodline_effect` applying across all Caliph-held counties with no `1050` cutoff (paired with `FCL1_bloodlines` adding flat `+1.0`/month alongside `+1000%` Development Growth).
- Unlock `fcl1_dismantle_islamic_hegemony_cb` directly in the Declare War UI (`group = invasion`, `500` base Prestige cost for players) for independent non-Ash'ari human players (`highest_held_title_tier >= tier_kingdom`, `current_date >= 1000.1.1`, bordering the Caliphate or `realm_size >= 40`, visible greyed-out via `*_display_regardless` using `trigger_if` so internal AI flags never appear in tooltips), restricting the target title to `h_islamic_caliphate`, tuning warscore for a continental Hegemony (`max_attacker_score_from_battles = 100`, `attacker_score_from_occupation_scale = 200`, `attacker_wargoal_percentage = 0.25`, `attacker_ticking_warscore = 0.05`, 24-month defender ticking delay), setting `ai_score = 0` so AI continues using the decision, and keeping it available after `1050.1.1`.
- Keep `fcl1_ai_dismantle_islamic_hegemony_decision` functional after `1050.1.1` while adding diplomatic range (`in_diplomatic_range`), military strength (`>= 15,000`, `>= 80%` of the Caliph's current strength if bordering or `>= 100%` if non-bordering), truce, and alliance guards.
- Update Rise of Islam Situation phase/parameter localization and add CB, army, and Abbasid resurrection localization keys.
- Replace hardcoded 67 Men-at-Arms invasion stacks in `fcl1_explayer_return_duchy_cb` with three defender-strength tiers (Small `<5k`: 16 stacks / 2 trebuchets, Medium `5k`–`20k`: 30 stacks / 4 trebuchets, Large `>20k`: 46 stacks / 6 trebuchets) via `fcl1_return_defender_combined_strength` and `fcl1_return_maa_tier`.
- Soften invasion scaling when `scope:defender` is a human player in fallback Passes 4–5: levy multiplier reduced from `2.0x` (cap `120,000`, floor `10,000`) to `1.25x` (cap `40,000`, floor `6,000`), and Men-at-Arms tier stepped down by one (minimum Small).
- Throttle `fcl1_process_explayer_returns_effect` to launch at most 1 ex-player return invasion per yearly pulse; other eligible dynasties stay at or above threshold and fire on subsequent years (and failed target lookups do not consume the yearly slot).

### Fixed
- Add missing `on_white_peace` and `on_defeat` outcomes (plus prestige changes and `add_truce_attacker_victory_effect` on victory), invalidate if attacker and defender share a `top_liege`, and batch `on_victory` vassal independence into a single baron-safe (`highest_held_title_tier >= tier_county`) transaction in `fcl1_dismantle_islamic_hegemony_cb`.
- Harden `fcl1_process_abbasid_resurrection_effect` and `fcl1_abbasid_resurrection_cb`: exclude defender spouses/truce/war targets from claimant selection, check active `fcl1_abbasid_resurrection_cb` wars across all rulers (covering heir inheritance), defer war chest and commander creation until `start_war` succeeds, guard `clear_saved_scope = fcl1_abbasid_spouse`, enforce `faith:ashari` on victory, and cap the legitimacy `while` loop (`count = 20`).

## v2.0.1

### Fixed
- Fix invalid `title:$TITULAR_KINGDOM$ = title:...` trigger comparisons in `fcl1_execute_explayer_return_for_nation_effect` (`common/scripted_effects/fcl1_explayer_returns_effects.txt`) that left `limit` blocks empty and caused non-Kavaland returning dynasties to receive `faith:rabbinism` (instead of their target duchy's local faith) and non-Etruria returning claimants to receive `blood_of_the_winner`.

## v2.0.0

### Added
- Add **Ex-Player Dynasty Return Invasions** for all 11 Imperator-era bloodline dynasties (`Turdetania`, `Getia`, `Roxolania`, `Cromenia`, `Icenia`, `Scandia`, `Etruria`, `Macedonia`, `Kavaland`, `Numidia`, and `Remia`): whenever an unplayed dynasty has zero landed living members for 2 consecutive yearly pulses (ignoring `house_vaisali_kasake` in India for Roxolania), a bloodline claimant (or revived 22-year-old scion with a fertile spouse) rallies a temporary landless host and launches `fcl1_explayer_return_duchy_cb` for a single duchy in its ancestral homeland or neighboring backup kingdoms, notifying all players via `fcl1_explayer_return.0001`.
- Add 11 uncreatable permanent titular kingdoms (`k_fcl1_return_turdetania` through `k_fcl1_return_remia`) using each nation's original Imperator RGB map color and Coat of Arms (`common/landed_titles/fcl1_explayer_returns_titles.txt`, `common/coat_of_arms/coat_of_arms/zzzz_fcl1_explayer_returns_coas.txt`), granted on invasion victory alongside feudalization, a supply-free standing garrison (`6,000` levies plus armored footmen, pikemen, bowmen, and trebuchets), and `500` gold; invasion hosts spawn as two supply-free armies (`2.0x` combined defender + ally strength plus mercenary headroom, `10,000`–`120,000` total levies, heavy Men-at-Arms, trebuchets, `1,500` gold, and 2 commanders), and failed or invalidated return wars apply a 15-year per-dynasty cooldown.
- Protect all counties and duchies held by human players or living human-player dynasties from return targeting and title transfers, exclude `d_latium` for Etruria, keep Kavaland strictly `rabbinism` (targeting Palestine and Rabbinism holy-site duchies first), and prefer pure AI non-Caliphate realms and ancestral county cultures before fallback targets.

### Fixed
- Restore missing UTF-8 BOM (`EF BB BF`) on `common/scripted_triggers/fcl1_rise_of_islam_triggers.txt` to eliminate CK3 lexer BOM warnings.

## v1.3.0

### Added
- Add repeatable player-only `Decolonize` decision (`fcl1_decolonize_decision`, available through `900`, costing `1,000` gold) that elevates every direct vassal outside your held de jure titles to a new titular title of the same tier as your primary title (preserving their Coat of Arms and map color, granting each decolonized ruler `1,000` gold with a 10-year mutual truce, and awarding `25` Prestige per released county plus `+50` per Duke / `+100` per King / `+400` per Emperor).

### Changed
- Lower AI priority for `fcl1_caliphate_vassalize_cb` (Caliphate Subjugation: `ai_score` `100000` -> `50`, and limit Conqueror AI evaluation to a `15%` roll behind `clan_invasion_war` and `major_religious_war` once the war chest is full) so the Caliphate primarily chooses Clan Invasions and standard Conqueror wars.

### Fixed
- Restore missing UTF-8 BOM (`EF BB BF`) on `localization/english/fcl1_rise_of_islam_l_english.yml` and `common/casus_belli_types/fcl1_rise_of_islam_wars.txt` so CK3 loads all Rise of Islam Situation, decision (`Flee to Germania`, `Submit to the Islamic Caliphate`, `Call the Caliph to Our Defense`), CB, and event localization keys.
- Add missing CK3 Situation localization keys (`situation_type_fcl1_rise_of_islam`, `situation_type_fcl1_rise_of_islam_desc`, `fcl1_rise_of_islam_sub_region_ashari_spread`, `fcl1_rise_of_islam_ashari_rulers`, and `fcl1_rise_of_islam_other_rulers` character-modifier breakdown labels) and align phase descriptions with the `890`–`1050` timeline.

## v1.1.0

### Added
- Include Islamic Caliphate Hegemony (`h_islamic_caliphate`) heartland and active realm in the Rise of Islam Situation, applying Ash'ari ruler buffs and `-0.1` monthly prestige plus a `-20%` faith conversion cost bonus to non-Ash'ari participant rulers during active spread phases.
- Add castle holding and Camelry (`camel_farms_01`) in `b_ad-dathina` (`c_subay`) and start `story_conqueror` for the starting Abbasid Caliph after lobby.
- Add Caliph (`h_islamic_caliphate` holder) as a defender (`add_defender`) in ongoing external defensive wars and cancel active wars with the Caliphate inconclusively when submitting via `fcl1_submit_to_islamic_caliphate_decision` or AI Ash'ari submission.
- Add `fcl1_caliphate_vassalize_cb` (Caliphate Subjugation, `group = vassalization`) for the `h_islamic_caliphate` holder against bordering independent kingdom/empire-tier human players (including Conqueror AI evaluation via `ai_start_best_war`), usurping their highest-tier title(s) and vassalizing both them and all their direct vassals under the Caliphate on victory.
- Add `fcl1_call_caliph_to_defensive_war_decision` allowing player vassals of `h_islamic_caliphate` to call the Caliph in as a defender (`add_defender`) once an external border/defensive war has lasted at least 5 years (`1,825` days).

### Changed
- Increase vassal opinion bonuses for Ash'ari rulers and switch starting Abbasid Caliph to `clan_government` (unlocking County/Duchy Conquest and Clan Invasion CBs).
- Move the final Rise of Islam consolidation phase and 3rd spread/invasion wave from `1100` to `1000`, and end the Situation in `1050`.
- Attach independent AI Ash'ari ruler submission directly to the `900` and `950` Rise of Islam Situation phases (`900`–`1000`).
- Require bordering an Islamic ruler (or their vassal) or having an Islamic liege to activate `fcl1_flee_to_germania_decision`.

### Fixed
- Fix `fcl1_flee_to_germania_decision`: capital is now always a county, each held county is surrendered to its own local ruler (higher titles and baronies to one landed ruler), the Germanian emperor is excluded, and destination duchies/fallback counties must be de jure Germania (e.g. Holland) or held in the Germania realm, never a foreign empire's realm; the allowlist drops Denmark (Bohemia, Germania Superior, Belgia, Frisia, Saxony, Central Germania).
- Fix `fcl1_ashkenazi_escape_decision`: invalid `adnanite` culture scope, Abbasid house for the fallback Caliph, zero-county grants, missing feudal/tribal-to-castle conversion, bloodline/human-dynasty/Germania-realm safeguards, an updated kingdom allowlist (Germania Superior, Saxony, Central Germania, Bohemia, Vistulia, Lithuania), and minor baronies being dumped on the Caliph; obligation changes are skipped for independent rulers in both escape decisions.
- Fix `fcl1_rise_islam_ruler_effects_concept` Phase Effects localization, decision pictures/confirmation keys, and `fcl1_islamic_invasion_cb` / `fcl1_dismantle_islamic_hegemony_cb` CB script errors.
- Fix `blood_of_muhammad_development_modifier` (`+1000%` Development Growth) and monthly Caliphate pulse hooks by replacing non-existent `monthly_global_pulse` with `on_game_start_after_lobby`, Situation `on_monthly`, and `quarterly_playable_pulse`.

## v1.0.6

- Initial mod upload to Steam Workshop
